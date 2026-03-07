"""Enhanced auth routes with multi-device session management."""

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
from app.auth.email_service import EmailNotificationService
from app.auth.activity_tracker import ActivityTracker
from app.auth.password_strength import PasswordStrength, SensitiveOperationProtection
from app.models import (
    User,
    UserStatus,
    UserRole,
    RefreshToken,
    UserDevice,
    UserSession,
    EmailConfirmationToken,
    SuspiciousLoginAttempt,
)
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
GENERIC_ERROR_MSG = "Invalid credentials"


def get_client_info(request: Request) -> tuple[str, str]:
    """Extract client IP and user agent from request.
    
    Args:
        request: FastAPI request object
        
    Returns:
        Tuple of (ip_address, user_agent)
    """
    # Get real IP (considering proxies)
    ip_address = request.headers.get("x-forwarded-for", request.client.host)
    if isinstance(ip_address, str) and "," in ip_address:
        ip_address = ip_address.split(",")[0].strip()
    
    user_agent = request.headers.get("user-agent", "Unknown")
    
    return ip_address, user_agent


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
    - Suspicious login detection
    - Location-based anomaly detection
    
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
    
    # Get client info
    ip_address, user_agent = get_client_info(http_request)
    
    # Fetch user - don't reveal if email exists
    user = db.query(User).filter(User.email == email).first()
    
    # Check lockout status first
    if user and user.status == UserStatus.LOCKED:
        if user.last_failed_login_at:
            lockout_expiry = user.last_failed_login_at + timedelta(minutes=ACCOUNT_LOCKOUT_DURATION_MINUTES)
            if datetime.utcnow() < lockout_expiry:
                logger.warning(f"Login blocked: user locked {email}")
                raise HTTPException(status_code=403, detail="Account temporarily locked. Try again later.")
            else:
                # Unlock after cooldown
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
        
        # Generic error
        logger.warning(f"Login failed: invalid credentials for {email}")
        raise HTTPException(status_code=401, detail=GENERIC_ERROR_MSG)
    
    # ========== MULTI-DEVICE SESSION MANAGEMENT ==========
    
    # Parse user agent and get device info
    platform = DeviceFingerprint.parse_user_agent(user_agent).get("platform", "Unknown")
    
    # Get or create device record
    device, is_new_device = SessionManager.get_or_create_device(
        user_id=str(user.user_id),
        user_agent=user_agent,
        platform=platform,
        ip_address=ip_address,
        db=db
    )
    
    # Get geolocation for new IP or if needed
    if not device.last_country_code or device.last_ip_address != ip_address:
        geo_info = await DeviceFingerprint.get_geolocation(ip_address)
        device.last_country_code = geo_info.get("country_code")
        device.last_country_name = geo_info.get("country_name")
        device.last_city = geo_info.get("city")
    else:
        geo_info = {
            "country_code": device.last_country_code,
            "country_name": device.last_country_name,
            "city": device.last_city,
        }
    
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
        SuspiciousLoginDetector.create_suspicious_login_record(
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
        
        # For HIGH severity, require additional verification
        if severity == "HIGH":
            # In future: require email verification or OTP
            logger.warning(f"HIGH severity suspicious login - may require additional auth")
    
    # Reset failed attempts on success
    user.failed_login_attempts = 0
    user.last_failed_login_at = None
    user.last_login_at = datetime.utcnow()
    
    # Update device last login
    device.last_login_at = datetime.utcnow()
    device.last_activity_at = datetime.utcnow()
    
    db.commit()
    
    # Generate tokens with token_version
    access_token, refresh_token = generate_jwt_tokens(
        user_id=str(user.user_id),
        email=user.email,
        role=user.role.value,
        token_version=user.token_version
    )
    
    # Store refresh token hash in RefreshToken table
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
    
    # Enforce session limit (invalidate oldest if exceeds limit)
    invalidated_old = SessionManager.enforce_session_limit(str(user.user_id), db)
    if invalidated_old:
        logger.info(
            f"Enforced session limit for user {user.user_id}: "
            f"invalidated session {invalidated_old.session_id}"
        )
    
    db.commit()
    
    logger.info(
        f"User logged in: {user.user_id} on device {device.device_name} "
        f"from {geo_info.get('country_name', 'Unknown')} ({ip_address})"
    )
    
    return AuthTokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.get("/sessions", response_model=list)
async def get_active_sessions(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get all active sessions for current user.
    
    Returns information about all devices user is logged into.
    
    Args:
        authorization: Bearer token in Authorization header
        db: Database session
        
    Returns:
        List of active sessions with device info
    """
    # Extract and verify token
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except (ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = payload.get("sub")
    
    # Get all active sessions
    sessions = SessionManager.get_active_sessions(user_id, db)
    
    result = []
    for sess in sessions:
        device = db.query(UserDevice).filter(UserDevice.device_id == sess.device_id).first()
        
        result.append({
            "session_id": sess.session_id,
            "device_id": sess.device_id,
            "device_name": device.device_name if device else "Unknown",
            "browser": device.browser_name if device else "Unknown",
            "os": device.os_name if device else "Unknown",
            "ip_address": sess.ip_address,
            "location": f"{sess.city}, {sess.country_name}" if sess.city else sess.country_name,
            "country_code": sess.country_code,
            "is_current": (sess.refresh_token_hash is not None),  # Current session
            "created_at": sess.created_at.isoformat(),
            "last_activity_at": sess.last_activity_at.isoformat(),
            "expires_at": sess.expires_at.isoformat(),
        })
    
    return result


@router.delete("/sessions/:session_id")
async def logout_device(
    session_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Logout from specific device (remote logout).
    
    Args:
        session_id: Session ID to invalidate
        authorization: Bearer token in Authorization header
        db: Database session
        
    Returns:
        Success message
    """
    # Verify token
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except (ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = payload.get("sub")
    
    # Verify session belongs to user
    session = db.query(UserSession).filter(UserSession.session_id == session_id).first()
    if not session or session.user_id != user_id:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Invalidate session
    SessionManager.invalidate_session(session_id, db)
    db.commit()
    
    logger.info(f"User {user_id} remotely logged out from session {session_id}")
    return {"message": "Session logged out successfully"}


@router.post("/logout")
async def logout(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Logout user from current device.
    
    Invalidates all refresh tokens for current session.
    
    Args:
        authorization: Bearer token in Authorization header
        db: Database session
        
    Returns:
        Success message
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
    
    # Invalidate all sessions (can be optional - per-session logout instead)
    # For now, leave sessions active so /sessions endpoint still shows them
    
    db.commit()
    
    logger.info(f"User logged out: {user_id}")
    return {"message": "Logged out successfully"}


@router.post("/change-password")
async def change_password(
    old_password: str,
    new_password: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Change user password - invalidates all sessions.
    
    Requires current password for confirmation.
    New password must meet strength requirements.
    
    Args:
        old_password: Current password
        new_password: New password (≥12 chars, mixed case, numbers, symbols)
        authorization: Bearer token
        db: Database session
        
    Returns:
        {
            "message": "Password changed successfully",
            "password_strength": {...}
        }
    """
    # Verify token
    try:
        scheme, token = authorization.split()
    except (ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify old password
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid password")
    
    # Validate new password strength
    strength = PasswordStrength.validate(new_password)
    
    if not strength["is_strong"]:
        logger.warning(
            f"Password change rejected for user {user_id}: "
            f"insufficient strength (score: {strength['score']})"
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Password is too weak",
                "score": strength["score"],
                "issues": strength["issues"],
                "suggestions": strength["suggestions"]
            }
        )
    
    # Check password hasn't been used recently (simple check - no history in DB yet)
    if new_password == old_password:
        raise HTTPException(status_code=400, detail="New password must be different from current")
    
    # Update password
    user.password_hash = hash_password(new_password)
    
    # Increment token version to invalidate all sessions
    user.token_version += 1
    
    # Invalidate all sessions and refresh tokens
    SessionManager.invalidate_all_user_sessions(user_id, db)
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id,
        RefreshToken.is_revoked == False
    ).update({"is_revoked": True, "revoked_at": datetime.utcnow()})
    
    db.commit()
    
    # Send email notification
    EmailNotificationService.send_password_changed_alert(
        user_email=user.email,
        user_name=user.email.split("@")[0]
    )
    
    logger.info(f"Password changed for user {user_id} - all sessions invalidated (strength: {strength['score']})")
    return {
        "message": "Password changed successfully. Please login again.",
        "password_strength": {
            "score": strength["score"],
            "is_strong": strength["is_strong"]
        }
    }



@router.post("/confirm-login-email")
def confirm_login_email(
    token_secret: str,
    suspicious_login_id: str,
    db: Session = Depends(get_db)
):
    """
    Confirm a suspicious login as legitimate using email token.
    
    This endpoint allows users to verify legitimate logins that were flagged
    as suspicious. Users receive an email with a confirmation link containing
    the token_secret and suspicious_login_id.
    
    Args:
        token_secret: The verification token sent via email
        suspicious_login_id: The ID of the suspicious login attempt to confirm
        db: Database session
        
    Returns:
        {"message": "Login confirmed as legitimate"}
        
    Raises:
        HTTPException: 400 if token invalid/expired, 404 if login not found
    """
    logger.info(f"Processing email confirmation for suspicious login: {suspicious_login_id}")
    
    # Find the email confirmation token
    confirmation_token = db.query(EmailConfirmationToken).filter(
        EmailConfirmationToken.token_secret == token_secret,
        EmailConfirmationToken.suspicious_login_id == suspicious_login_id
    ).first()
    
    if not confirmation_token:
        logger.warning(f"Invalid confirmation token for suspicious login: {suspicious_login_id}")
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation token"
        )
    
    # Check if token is expired
    if confirmation_token.is_expired or datetime.utcnow() > confirmation_token.expires_at:
        logger.warning(f"Confirmation token expired for suspicious login: {suspicious_login_id}")
        confirmation_token.is_expired = True
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="Confirmation token has expired. Please request a new login alert."
        )
    
    # Check if already confirmed
    if confirmation_token.is_confirmed:
        logger.info(f"Confirmation token already used for suspicious login: {suspicious_login_id}")
        raise HTTPException(
            status_code=400,
            detail="This login has already been confirmed"
        )
    
    # Find the suspicious login record
    suspicious_login = db.query(SuspiciousLoginAttempt).filter(
        SuspiciousLoginAttempt.id == suspicious_login_id
    ).first()
    
    if not suspicious_login:
        logger.warning(f"Suspicious login not found: {suspicious_login_id}")
        raise HTTPException(
            status_code=404,
            detail="Suspicious login record not found"
        )
    
    # Verify token belongs to this suspicious login
    if confirmation_token.suspicious_login_id != suspicious_login.id:
        logger.warning(f"Token mismatch for suspicious login confirmation: {suspicious_login_id}")
        raise HTTPException(
            status_code=400,
            detail="Token does not match this login attempt"
        )
    
    # Mark token as confirmed
    confirmation_token.is_confirmed = True
    confirmation_token.confirmed_at = datetime.utcnow()
    
    # Mark suspicious login as legitimate and resolved
    suspicious_login.user_confirmed_legitimate = True
    suspicious_login.is_resolved = True
    suspicious_login.resolution_timestamp = datetime.utcnow()
    
    db.commit()
    
    logger.info(
        f"Suspicious login confirmed as legitimate: {suspicious_login_id} "
        f"(user: {suspicious_login.user_id}, device: {suspicious_login.device_id})"
    )
    
    return {"message": "Login confirmed as legitimate. You may continue using your account."}


@router.get("/sessions/activity")
def get_session_activity(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """
    Get activity status for all user sessions.
    
    Returns detailed information about all active and inactive sessions,
    including idle duration, timeout status, and device information.
    
    Args:
        authorization: Bearer token from JWT
        db: Database session
        
    Returns:
        {
            "user_id": "...",
            "total_sessions": 3,
            "active_sessions": 2,
            "idle_sessions": 1,
            "sessions": [
                {
                    "session_id": "...",
                    "device_name": "Chrome on Windows",
                    "idle_duration_minutes": 5,
                    "will_timeout_in_minutes": 25,
                    "is_idle": false,
                    "is_active": true,
                    ...
                }
            ]
        }
    """
    # Extract user from token
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.replace("Bearer ", "").strip()
    
    try:
        payload = verify_jwt_token(token)
        user_id = payload.get("user_id")
    except Exception as e:
        logger.warning(f"Invalid token in activity request: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get activity stats
    stats = ActivityTracker.get_activity_stats(user_id, db)
    
    logger.info(
        f"Activity status retrieved for user {user_id}: "
        f"{stats['active_sessions']} active, {stats['idle_sessions']} idle"
    )
    
    return stats


@router.post("/sessions/logout-idle")
def logout_idle_sessions(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """
    Logout all idle sessions for current user.
    
    Deactivates sessions that have exceeded the inactivity timeout threshold.
    This helps users manage stale sessions from idle devices.
    
    Args:
        authorization: Bearer token from JWT
        db: Database session
        
    Returns:
        {"message": "2 idle sessions logged out"}
    """
    # Extract user from token
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.replace("Bearer ", "").strip()
    
    try:
        payload = verify_jwt_token(token)
        user_id = payload.get("user_id")
    except Exception as e:
        logger.warning(f"Invalid token in logout-idle request: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Logout idle sessions
    count = ActivityTracker.logout_idle_sessions(user_id, db)
    
    logger.info(f"Logged out {count} idle sessions for user {user_id}")
    
    return {"message": f"{count} idle sessions logged out"}


@router.post("/sessions/check-timeout")
def check_session_timeout(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """
    Check if current session has timed out due to inactivity.
    
    Validates that user's sessions have not exceeded the inactivity timeout.
    If timeout is detected, session is deactivated.
    
    Args:
        authorization: Bearer token from JWT
        db: Database session
        
    Returns:
        {"is_valid": true/false, "error_message": "message if invalid"}
        
    Raises:
        HTTPException: 401 if session timed out
    """
    # Extract user from token
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.replace("Bearer ", "").strip()
    
    try:
        payload = verify_jwt_token(token)
        user_id = payload.get("user_id")
    except Exception as e:
        logger.warning(f"Invalid token in timeout check: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Check timeout
    is_valid, error_msg = ActivityTracker.check_session_timeout(user_id, db)
    
    if not is_valid:
        logger.warning(f"Session timeout detected for user {user_id}: {error_msg}")
        raise HTTPException(status_code=401, detail=error_msg)
    
    return {"is_valid": True}


@router.post("/reauth")
async def reauth(
    password: str,
    operation: str = "change_password",
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """
    Re-authenticate user for sensitive operations.
    
    Generates a short-lived reauth token (valid for 5 minutes) that allows
    performing sensitive operations like password change, email change, or 2FA management.
    
    Args:
        password: User's current password for verification
        operation: Sensitive operation type (change_password, change_email, etc)
        authorization: Bearer token from JWT
        db: Database session
        
    Returns:
        {
            "reauth_token": "short-lived-token",
            "expires_at": "2026-03-03T22:34:30Z",
            "operation": "change_password",
            "requires_mfa": false
        }
        
    Raises:
        HTTPException: 401 if password invalid, 403 if MFA required
    """
    # Extract user from token
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.replace("Bearer ", "").strip()
    
    try:
        payload = verify_jwt_token(token)
        user_id = payload.get("user_id")
    except Exception as e:
        logger.warning(f"Invalid token in reauth request: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify password
    if not verify_password(password, user.password_hash):
        logger.warning(f"Invalid password in reauth request for user {user_id}")
        raise HTTPException(status_code=401, detail="Invalid password")
    
    # Check operation configuration
    op_config = SensitiveOperationProtection.get_operation_config(operation)
    
    # Check if MFA is required and enabled
    if op_config.get("requires_mfa") and not user.totp_enabled:
        logger.warning(
            f"MFA required for operation {operation} but not enabled for user {user_id}"
        )
        raise HTTPException(
            status_code=403,
            detail="MFA is required for this operation. Please enable 2FA first."
        )
    
    # Generate short-lived reauth token (5 minutes)
    from app.auth.jwt import generate_jwt_tokens, encode_jwt
    
    reauth_expires = datetime.utcnow() + timedelta(
        minutes=SensitiveOperationProtection.REAUTH_TIMEOUT_MINUTES
    )
    
    # Create special reauth token with limited scope
    reauth_payload = {
        "sub": user_id,
        "email": user.email,
        "type": "reauth",
        "operation": operation,
        "exp": reauth_expires
    }
    
    # Use JWT signing
    reauth_token = encode_jwt(reauth_payload, token_type="access")
    
    logger.info(
        f"Reauth token generated for user {user_id}, operation: {operation}, "
        f"expires: {reauth_expires}"
    )
    
    return {
        "reauth_token": reauth_token,
        "expires_at": reauth_expires.isoformat(),
        "expires_in_minutes": SensitiveOperationProtection.REAUTH_TIMEOUT_MINUTES,
        "operation": operation,
        "requires_mfa": op_config.get("requires_mfa", False)
    }


@router.post("/validate-reauth")
async def validate_reauth(
    reauth_token: str,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """
    Validate a reauth token before performing sensitive operation.
    
    Args:
        reauth_token: Reauth token from /reauth endpoint
        authorization: Bearer token from JWT
        db: Database session
        
    Returns:
        {
            "is_valid": true,
            "operation": "change_password",
            "user_id": "..."
        }
        
    Raises:
        HTTPException: 401 if token invalid/expired
    """
    # Extract user from main token
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = authorization.replace("Bearer ", "").strip()
    
    try:
        payload = verify_jwt_token(token)
        user_id = payload.get("user_id")
    except Exception as e:
        logger.warning(f"Invalid token in validate-reauth request: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Verify reauth token
    try:
        reauth_payload = verify_jwt_token(reauth_token)
        
        # Check token type
        if reauth_payload.get("type") != "reauth":
            raise HTTPException(status_code=401, detail="Invalid reauth token")
        
        # Check user matches
        if reauth_payload.get("sub") != user_id:
            logger.warning(
                f"Reauth token user mismatch: {reauth_payload.get('sub')} vs {user_id}"
            )
            raise HTTPException(status_code=401, detail="Token does not match user")
        
    except Exception as e:
        logger.warning(f"Invalid reauth token: {e}")
        raise HTTPException(status_code=401, detail="Invalid or expired reauth token")
    
    logger.info(
        f"Reauth token validated for user {user_id}, "
        f"operation: {reauth_payload.get('operation')}"
    )
    
    return {
        "is_valid": True,
        "user_id": user_id,
        "operation": reauth_payload.get("operation")
    }
