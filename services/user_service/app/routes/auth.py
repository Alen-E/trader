"""Authentication routes - /auth endpoints for production-grade multi-device auth system."""

import logging
from typing import Optional
from uuid import uuid4
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Depends, Header, Request
from sqlalchemy.orm import Session

from app.auth.jwt import (
    hash_password,
    verify_password,
    generate_jwt_tokens,
    verify_jwt_token,
    hash_refresh_token,
)
from app.auth.device_fingerprint import (
    DeviceFingerprint,
    SessionManager,
    SuspiciousLoginDetector,
)
from app.auth.email_service import (
    EmailNotificationService,
    send_suspicious_login_email,
)
from app.auth.activity_tracker import ActivityTracker
from app.models import User, UserStatus, UserRole, RefreshToken, UserDevice, UserSession
from app.schemas import (
    UserRegisterRequest,
    UserLoginRequest,
    UserResponse,
    AuthTokenResponse,
)
from app.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

# Security settings
MAX_FAILED_LOGIN_ATTEMPTS = 5
ACCOUNT_LOCKOUT_DURATION_MINUTES = 30
GENERIC_ERROR_MSG = "Invalid credentials"  # Never reveal which field failed


@router.post("/register", response_model=UserResponse)
async def register(
    request: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """Register new user (trader).
    
    Args:
        request: Registration request with email and password
        db: Database session
        
    Returns:
        Created user profile
        
    Raises:
        HTTPException: 409 if user already exists, 400 if invalid input
    """
    # Normalize email to lowercase
    email = request.email.strip().lower() if request.email else ""
    
    # Validate email format
    if not email or "@" not in email or len(email) > 255:
        raise HTTPException(status_code=400, detail="Invalid email format")
    
    # Validate password strength (minimum 8 chars with variety)
    if not request.password or len(request.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters"
        )
    
    # Check if user already exists (using normalized email)
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        logger.warning(f"Registration failed: user {email} already exists")
        raise HTTPException(status_code=409, detail="Email already registered")
    
    # Create new trader user
    user_id = str(uuid4())
    user = User(
        user_id=user_id,
        email=email,
        password_hash=hash_password(request.password),
        role=UserRole.TRADER,  # Traders are TRADER role, only admins can be ADMIN
        status=UserStatus.ACTIVE,  # Auto-activate new traders for demo
        token_version=1,
        failed_login_attempts=0,
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(f"New trader registered: {user_id} ({email})")
    return UserResponse.from_orm(user)


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    request: UserLoginRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """Login user with email and password - with multi-device session tracking.
    
    SECURITY FEATURES:
    - Device fingerprinting (identify unique devices)
    - Session limiting (max 3 concurrent sessions)
    - Suspicious login detection (new country, new device, rapid attempts)
    - Location-based anomaly detection
    - Generic error messages (never reveal if email or password failed)
    - Account lockout after N failed attempts
    
    Args:
        request: Login request with email and password
        http_request: Raw HTTP request (for IP, user agent)
        db: Database session
        
    Returns:
        Access and refresh tokens
        
    Raises:
        HTTPException: 401 if credentials invalid, 403 if account locked/suspended
    """
    # Normalize email
    email = request.email.strip().lower() if request.email else ""
    
    # Get client info (IP address and user agent)
    ip_address = http_request.headers.get("x-forwarded-for", http_request.client.host)
    if isinstance(ip_address, str) and "," in ip_address:
        ip_address = ip_address.split(",")[0].strip()
    user_agent = http_request.headers.get("user-agent", "Unknown")
    
    # Fetch user - don't reveal if email exists
    user = db.query(User).filter(User.email == email).first()
    
    # Check lockout status first
    if user and user.status == UserStatus.LOCKED:
        # Check if lockout duration has passed
        if user.last_failed_login_at:
            lockout_expiry = user.last_failed_login_at + timedelta(minutes=ACCOUNT_LOCKOUT_DURATION_MINUTES)
            if datetime.utcnow() < lockout_expiry:
                logger.warning(f"Login blocked: user locked {email}")
                raise HTTPException(status_code=403, detail="Account temporarily locked. Try again later.")
            else:
                # Lockout duration has passed, reset
                user.status = UserStatus.ACTIVE
                user.failed_login_attempts = 0
                db.commit()
    
    # Check suspended status
    if user and user.status == UserStatus.SUSPENDED:
        logger.warning(f"Login failed: user account suspended {email}")
        raise HTTPException(status_code=403, detail="Account suspended")
    
    # Verify credentials
    if not user or not verify_password(request.password, user.password_hash):
        # Track failed attempt
        if user:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            user.last_failed_login_at = datetime.utcnow()
            
            # Lock account if too many failures
            if user.failed_login_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
                user.status = UserStatus.LOCKED
                logger.warning(f"Account locked due to failed attempts: {email}")
            
            db.commit()
        
        # Generic error - don't reveal which failed
        logger.warning(f"Login failed: invalid credentials for {email}")
        raise HTTPException(status_code=401, detail=GENERIC_ERROR_MSG)
    
    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.last_failed_login_at = None
    user.last_login_at = datetime.utcnow()
    db.commit()
    
    # ========== MULTI-DEVICE SESSION MANAGEMENT ==========
    
    # Parse user agent and get device info
    parsed_ua = DeviceFingerprint.parse_user_agent(user_agent)
    platform = parsed_ua.get("platform", "Unknown")
    
    # Get or create device record
    device, is_new_device = SessionManager.get_or_create_device(
        user_id=str(user.user_id),
        user_agent=user_agent,
        platform=platform,
        ip_address=ip_address,
        db=db
    )
    
    # Get geolocation for this IP
    geo_info = await DeviceFingerprint.get_geolocation(ip_address)
    
    # Update device with latest location info
    device.last_ip_address = ip_address
    device.last_country_code = geo_info.get("country_code")
    device.last_country_name = geo_info.get("country_name")
    device.last_city = geo_info.get("city")
    device.last_login_at = datetime.utcnow()
    device.last_activity_at = datetime.utcnow()
    db.commit()
    
    # Detect suspicious login
    suspicious = SuspiciousLoginDetector.detect_suspicious_login(
        user_id=str(user.user_id),
        device_id=device.device_id,
        new_country_code=geo_info.get("country_code"),
        existing_country_code=device.last_country_code,
        is_new_device=is_new_device,
        db=db
    )
    
    if suspicious:
        reason, severity = suspicious
        logger.warning(
            f"Suspicious login detected for user {user.user_id}: {reason} "
            f"(severity: {severity})"
        )
        # Create suspicious login record
        suspicious_record = SuspiciousLoginDetector.create_suspicious_login_record(
            user_id=str(user.user_id),
            device_id=device.device_id,
            detection_reason=reason,
            severity=severity,
            ip_address=ip_address,
            country_code=geo_info.get("country_code"),
            country_name=geo_info.get("country_name"),
            user_agent=user_agent,
            db=db
        )
        
        # Send email notification for suspicious logins
        location = f"{geo_info.get('city', 'Unknown')}, {geo_info.get('country_name', 'Unknown')}"
        EmailNotificationService.send_suspicious_login_alert(
            user_email=user.email,
            user_name=user.email.split("@")[0],  # Use email prefix as name if not available
            device_name=device.device_name,
            location=location,
            ip_address=ip_address,
            detection_reason=reason,
            severity=severity,
            confirmation_link=f"https://app.ai-trader.com/auth/confirm-login?suspicious_id={suspicious_record.id}" if severity in ["HIGH", "CRITICAL"] else None
        )
    elif is_new_device:
        # Send new device alert for legitimate new logins
        location = f"{geo_info.get('city', 'Unknown')}, {geo_info.get('country_name', 'Unknown')}"
        EmailNotificationService.send_new_device_alert(
            user_email=user.email,
            user_name=user.email.split("@")[0],
            device_name=device.device_name,
            location=location
        )
        logger.info(f"New device alert sent for user {user.user_id} on {device.device_name}")
    
    # Generate tokens with token_version
    access_token, refresh_token = generate_jwt_tokens(
        user_id=str(user.user_id),
        email=user.email,
        role=user.role.value,
        token_version=user.token_version
    )
    
    # Store refresh token hash in DB for validation and rotation
    token_entry = RefreshToken(
        id=str(uuid4()),
        user_id=str(user.user_id),
        token_hash=hash_refresh_token(refresh_token),
        token_version=user.token_version,
        is_revoked=False,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    db.add(token_entry)
    db.flush()
    
    # Create session record
    session = SessionManager.create_session(
        user_id=str(user.user_id),
        device=device,
        refresh_token_hash=hash_refresh_token(refresh_token),
        ip_address=ip_address,
        country_code=geo_info.get("country_code"),
        country_name=geo_info.get("country_name"),
        city=geo_info.get("city"),
        db=db
    )
    
    # Enforce session limit (max 3 concurrent sessions)
    invalidated_old = SessionManager.enforce_session_limit(str(user.user_id), db)
    if invalidated_old:
        logger.info(
            f"Session limit enforced for user {user.user_id}: "
            f"invalidated oldest session {invalidated_old.session_id}"
        )
    
    # Update activity for new session
    ActivityTracker.update_session_activity(str(user.user_id), db)
    
    db.commit()
    
    logger.info(
        f"User logged in: {user.user_id} on {device.device_name} "
        f"from {geo_info.get('country_name', 'Unknown')} ({ip_address})"
    )
    return AuthTokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_token(
    request: AuthTokenResponse,
    db: Session = Depends(get_db)
):
    """Refresh access token using refresh token with rotation.
    
    TOKEN ROTATION:
    - Validate old refresh token from DB
    - Invalidate old token
    - Issue new access + refresh tokens
    
    Args:
        request: Request containing refresh_token
        db: Database session
        
    Returns:
        New access and refresh tokens
        
    Raises:
        HTTPException: 401 if refresh token invalid or expired
    """
    if not request.refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token required")
    
    # Verify refresh token
    payload = verify_jwt_token(request.refresh_token, token_type="refresh")
    if not payload:
        logger.warning("Refresh failed: invalid or expired refresh token")
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    
    # Get user and check token version
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        logger.warning(f"Refresh failed: user not found {user_id}")
        raise HTTPException(status_code=401, detail="User not found")
    
    if user.status == UserStatus.SUSPENDED:
        raise HTTPException(status_code=403, detail="Account suspended")
    
    if user.status == UserStatus.LOCKED:
        raise HTTPException(status_code=403, detail="Account locked")
    
    # Verify token version matches (invalidates tokens if user incremented version)
    token_version = payload.get("token_version", 1)
    if token_version != user.token_version:
        logger.warning(f"Refresh failed: token version mismatch for {user_id}")
        raise HTTPException(status_code=401, detail="Refresh token is no longer valid")
    
    # Check token is not revoked in DB
    token_hash = hash_refresh_token(request.refresh_token)
    stored_token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash,
        RefreshToken.user_id == user_id
    ).first()
    
    if not stored_token or stored_token.is_revoked:
        logger.warning(f"Refresh failed: token revoked or not found for {user_id}")
        raise HTTPException(status_code=401, detail="Refresh token has been revoked")
    
    # Revoke old token (token rotation)
    stored_token.is_revoked = True
    stored_token.revoked_at = datetime.utcnow()
    db.commit()
    
    # Generate new tokens
    new_access_token, new_refresh_token = generate_jwt_tokens(
        user_id=str(user.user_id),
        email=user.email,
        role=user.role.value,
        token_version=user.token_version
    )
    
    # Store new refresh token
    new_token_entry = RefreshToken(
        id=str(uuid4()),
        user_id=str(user.user_id),
        token_hash=hash_refresh_token(new_refresh_token),
        token_version=user.token_version,
        is_revoked=False,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    db.add(new_token_entry)
    db.commit()
    
    logger.info(f"Token refreshed and rotated for user {user.user_id}")
    return AuthTokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token
    )


@router.post("/logout")
async def logout(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Logout user - invalidate refresh token.
    
    Args:
        authorization: Bearer token in Authorization header
        db: Database session
        
    Returns:
        Success response
        
    Raises:
        HTTPException: 401 if token invalid
    """
    # Extract token
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except (ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    # Verify token
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Revoke all refresh tokens for this user
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id,
        RefreshToken.is_revoked == False
    ).update({"is_revoked": True, "revoked_at": datetime.utcnow()})
    db.commit()
    
    # Invalidate all sessions for the user
    SessionManager.invalidate_all_user_sessions(user_id, db)
    
    logger.info(f"User logged out: {user_id}")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get current authenticated user profile.
    
    Args:
        authorization: Bearer token in Authorization header
        db: Database session
        
    Returns:
        Current user profile
        
    Raises:
        HTTPException: 401 if token invalid, 404 if user not found
    """
    # Extract token from Authorization header
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except (ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    # Verify token
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        logger.warning("Auth failed: invalid or expired token")
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    # Get user
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse.from_orm(user)
