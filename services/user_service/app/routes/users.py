"""User Service Routes."""

import logging
import uuid
from datetime import datetime
from typing import Optional
import sys
import os

from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.orm import Session

try:
    from app.notification_client import get_notification_client
    notification_client = get_notification_client()
except Exception as e:
    notification_client = None
    logging.warning(f"Notification client not available: {e}")

from app.auth import (
    hash_password,
    verify_password,
    generate_jwt_tokens,
    verify_jwt_token,
    generate_totp_secret,
    verify_totp,
    get_totp_provisioning_uri,
)
from app.models import User, UserStatus, KYCStatus, UserRole
from app.schemas import (
    UserRegisterRequest,
    UserLoginRequest,
    Verify2FARequest,
    UserResponse,
    AuthTokenResponse,
    TOTP2FASetupResponse,
    AdminUserListResponse,
)
from app.events import UserCreatedEvent, UserAuthenticatedEvent, UserKYCApprovedEvent
from app.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["users"])

# Event sequence counter (in production, use distributed sequence generator)
_sequence_counter = 0


def _get_next_sequence() -> int:
    """Get next event sequence."""
    global _sequence_counter
    _sequence_counter += 1
    return _sequence_counter


def _emit_event(event) -> None:
    """Emit deterministic event.
    
    In production, this would:
    - Write to event store
    - Publish to Kafka/RabbitMQ
    - Trigger replicas
    """
    logger.info(f"Event emitted: {event.event_type} - {event.to_dict()}")


@router.post("/register", response_model=UserResponse)
async def register(
    request: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """Register new user.
    
    Args:
        request: Registration request
        db: Database session
        
    Returns:
        Created user
        
    Raises:
        HTTPException: If user already exists
    """
    # Check if user exists
    existing = db.query(User).filter(User.email == request.email).first()
    if existing:
        logger.warning(f"Registration failed: user {request.email} already exists")
        raise HTTPException(status_code=409, detail="User already exists")
    
    # Create user with string UUID
    user_id = str(uuid.uuid4())
    user = User(
        user_id=user_id,
        email=request.email,
        password_hash=hash_password(request.password),
        status=UserStatus.PENDING_KYC,
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Send welcome notification
    if notification_client:
        try:
            notification_client.send_webhook_notification(
                user_id=user_id,
                webhook_url="https://webhook.example.com/user-created",
                trigger_type="user_created",
                message=f"Welcome! Your account {request.email} has been created successfully."
            )
        except Exception as e:
            logger.warning(f"Failed to send registration notification: {e}")
    
    # Emit event
    event = UserCreatedEvent(
        event_id=str(uuid.uuid4()),
        event_type="user_created",
        sequence=_get_next_sequence(),
        event_time=datetime.utcnow(),
        user_id=str(user_id),
        email=request.email,
    )
    _emit_event(event)
    
    logger.info(f"User registered: {user_id}")
    return UserResponse.from_orm(user)


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    request: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """Login user.
    
    Args:
        request: Login request
        db: Database session
        
    Returns:
        Access and refresh tokens
        
    Raises:
        HTTPException: If credentials invalid
    """
    user = db.query(User).filter(User.email == request.email).first()
    
    if not user or not verify_password(request.password, user.password_hash):
        logger.warning(f"Login failed: invalid credentials for {request.email}")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if user.status == UserStatus.SUSPENDED:
        logger.warning(f"Login failed: user {request.email} is suspended")
        raise HTTPException(status_code=403, detail="User is suspended")
    
    # Check 2FA status
    if user.totp_enabled:
        # Return temporary token valid for 2FA verification
        temp_token, _ = generate_jwt_tokens(str(user.user_id), user.email)
        return AuthTokenResponse(access_token=temp_token)
    
    # Generate tokens
    access_token, refresh_token = generate_jwt_tokens(str(user.user_id), user.email)
    
    # Update last login
    user.last_login_at = datetime.utcnow()
    db.commit()
    
    # Emit event
    event = UserAuthenticatedEvent(
        event_id=str(uuid.uuid4()),
        event_type="user_authenticated",
        sequence=_get_next_sequence(),
        event_time=datetime.utcnow(),
        user_id=str(user.user_id),
        email=user.email,
    )
    _emit_event(event)
    
    logger.info(f"User logged in: {user.user_id}")
    return AuthTokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/verify-2fa")
async def verify_2fa(
    request: Verify2FARequest,
    db: Session = Depends(get_db)
):
    """Verify 2FA code and return tokens.
    
    Args:
        request: Verification request with token and code
        db: Database session
        
    Returns:
        Auth tokens
        
    Raises:
        HTTPException: If verification fails
    """
    # Decode temporary token
    payload = verify_jwt_token(request.token)
    if not payload:
        logger.warning(f"2FA verification failed: invalid token")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user or not user.totp_enabled:
        logger.warning(f"2FA verification failed: user not found or 2FA not enabled")
        raise HTTPException(status_code=401, detail="2FA not enabled")
    
    # Verify TOTP code
    if not verify_totp(user.totp_secret, request.code):
        logger.warning(f"2FA verification failed: invalid code for {user.email}")
        raise HTTPException(status_code=401, detail="Invalid 2FA code")
    
    # Generate final tokens
    access_token, refresh_token = generate_jwt_tokens(str(user.user_id), user.email)
    
    logger.info(f"2FA verified for user {user.user_id}")
    return AuthTokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/2fa/setup", response_model=TOTP2FASetupResponse)
async def setup_2fa(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Setup 2FA for user.
    
    Args:
        authorization: Bearer token
        db: Database session
        
    Returns:
        TOTP secret and provisioning URI
        
    Raises:
        HTTPException: If auth fails
    """
    # Extract token
    try:
        token = authorization.replace("Bearer ", "")
    except:
        raise HTTPException(status_code=401, detail="Invalid auth header")
    
    payload = verify_jwt_token(token)
    if not payload:
        logger.warning("2FA setup: invalid token")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate TOTP secret
    secret = generate_totp_secret()
    provisioning_uri = get_totp_provisioning_uri(user.email, secret)
    
    logger.info(f"2FA setup initiated for user {user.user_id}")
    return TOTP2FASetupResponse(secret=secret, provisioning_uri=provisioning_uri)


@router.post("/2fa/confirm")
async def confirm_2fa(
    code: str,
    secret: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Confirm 2FA setup.
    
    Args:
        code: TOTP code
        secret: TOTP secret
        authorization: Bearer token
        db: Database session
        
    Returns:
        Success message
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify code
    if not verify_totp(secret, code):
        raise HTTPException(status_code=400, detail="Invalid code")
    
    # Save secret
    user.totp_secret = secret
    user.totp_enabled = True
    db.commit()
    
    logger.info(f"2FA enabled for user {user.user_id}")
    return {"message": "2FA enabled successfully"}


@router.get("/me", response_model=UserResponse)
async def get_profile(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get current user profile.
    
    Args:
        authorization: Bearer token
        db: Database session
        
    Returns:
        User profile
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse.from_orm(user)


@router.get("/admin/users", response_model=AdminUserListResponse)
async def list_users(
    skip: int = 0,
    limit: int = 100,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """List all users (admin only).
    
    Args:
        skip: Skip first N users
        limit: Limit results
        authorization: Bearer token
        db: Database session
        
    Returns:
        List of users
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user or user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    users = db.query(User).offset(skip).limit(limit).all()
    total = db.query(User).count()
    
    return AdminUserListResponse(
        users=[UserResponse.from_orm(u) for u in users],
        total=total
    )


@router.post("/admin/suspend/{user_id}")
async def suspend_user(
    user_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Suspend user (admin only).
    
    Args:
        user_id: User ID to suspend
        authorization: Bearer token
        db: Database session
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    admin_id = payload.get("sub")
    admin = db.query(User).filter(User.user_id == admin_id).first()
    
    if not admin or admin.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.status = UserStatus.SUSPENDED
    db.commit()
    
    logger.info(f"User {user_id} suspended by admin {admin_id}")
    return {"message": "User suspended"}
