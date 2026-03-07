"""User Service Models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Boolean, Enum as SQLEnum, Integer
from sqlalchemy.ext.declarative import declarative_base

# Use String for UUID to support both SQLite and PostgreSQL
Base = declarative_base()


class UserRole(str, Enum):
    """User roles."""
    TRADER = "TRADER"  # Regular trader with limited access
    ADMIN = "ADMIN"    # Administrator with full access
    COMPLIANCE = "COMPLIANCE"  # Compliance officer


class UserStatus(str, Enum):
    """User status."""
    PENDING_KYC = "PENDING_KYC"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    LOCKED = "LOCKED"  # Locked after failed attempts


class KYCStatus(str, Enum):
    """KYC status."""
    NOT_STARTED = "NOT_STARTED"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class User(Base):
    """User model."""
    __tablename__ = "users"

    # Use String(36) to store UUID as string for SQLite compatibility
    user_id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.TRADER, nullable=False)
    status = Column(SQLEnum(UserStatus), default=UserStatus.PENDING_KYC, nullable=False)
    
    # Token versioning for refresh token rotation
    token_version = Column(Integer, default=1, nullable=False)  # Increment on logout/refresh
    
    # Failed login tracking
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    last_failed_login_at = Column(DateTime, nullable=True)
    
    # 2FA
    totp_secret = Column(String(32), nullable=True)
    totp_enabled = Column(Boolean, default=False)
    
    # KYC
    kyc_status = Column(SQLEnum(KYCStatus), default=KYCStatus.NOT_STARTED, nullable=False)
    kyc_provider_reference = Column(String(255), nullable=True)
    kyc_approved_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<User(user_id={self.user_id}, email={self.email})>"


class RefreshToken(Base):
    """Refresh token tracking for token rotation."""
    __tablename__ = "refresh_tokens"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    token_hash = Column(String(255), nullable=False, unique=True)  # Hash of refresh token
    token_version = Column(Integer, nullable=False)  # Token version at issue time
    is_revoked = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<RefreshToken(user_id={self.user_id}, token_version={self.token_version})>"


class UserDevice(Base):
    """Device fingerprint for multi-device session tracking."""
    __tablename__ = "user_devices"
    
    device_id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    
    # Device fingerprint
    user_agent = Column(String(512), nullable=True)  # Browser/client identifier
    platform = Column(String(100), nullable=True)  # Windows, macOS, Linux, iOS, Android
    device_hash = Column(String(255), unique=True, nullable=False)  # SHA256(user_agent + platform + uuid)
    
    # Location tracking
    last_ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    last_country_code = Column(String(2), nullable=True)  # ISO country code
    last_country_name = Column(String(100), nullable=True)
    last_city = Column(String(100), nullable=True)
    
    # Device metadata
    device_name = Column(String(255), nullable=True)  # User-friendly name (e.g., "Chrome on MacBook")
    browser_name = Column(String(100), nullable=True)
    browser_version = Column(String(50), nullable=True)
    os_name = Column(String(100), nullable=True)
    os_version = Column(String(50), nullable=True)
    
    # Trust status
    is_trusted = Column(Boolean, default=False, nullable=False)  # User manually trusted this device
    
    # Activity tracking
    last_activity_at = Column(DateTime, nullable=True)  # Last time device was used
    last_login_at = Column(DateTime, nullable=True)  # Last successful login from this device
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<UserDevice(user_id={self.user_id}, device_name={self.device_name})>"


class UserSession(Base):
    """Active user sessions for multi-device management."""
    __tablename__ = "user_sessions"
    
    session_id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    device_id = Column(String(36), nullable=False, index=True)  # Link to UserDevice
    
    # Session binding
    refresh_token_hash = Column(String(255), nullable=True)  # Link to specific refresh token
    access_token_version = Column(Integer, default=1, nullable=False)  # Track session token version
    
    # Location info at login time
    ip_address = Column(String(45), nullable=True)
    country_code = Column(String(2), nullable=True)
    country_name = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    
    # Session state
    is_active = Column(Boolean, default=True, nullable=False)
    is_suspect = Column(Boolean, default=False, nullable=False)  # Flagged as suspicious login
    
    # Activity tracking
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_activity_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)  # Session expiry (7 days)
    locked_until = Column(DateTime, nullable=True)  # Locked until user confirms (suspicious login)
    
    def __repr__(self):
        return f"<UserSession(user_id={self.user_id}, device_id={self.device_id}, is_active={self.is_active})>"


class SuspiciousLoginAttempt(Base):
    """Track suspicious login attempts for security auditing."""
    __tablename__ = "suspicious_login_attempts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    device_id = Column(String(36), nullable=True)  # Device if identified
    
    # Detection reason
    detection_reason = Column(String(255), nullable=False)  # e.g., "new_country", "new_device", "rapid_login"
    severity = Column(String(20), default="MEDIUM", nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    
    # Context
    ip_address = Column(String(45), nullable=True)
    country_code = Column(String(2), nullable=True)
    country_name = Column(String(100), nullable=True)
    user_agent = Column(String(512), nullable=True)
    
    # Resolution
    is_resolved = Column(Boolean, default=False, nullable=False)
    user_confirmed_legitimate = Column(Boolean, nullable=True)  # True if user confirmed it was them
    admin_action = Column(String(255), nullable=True)  # Admin-taken action
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<SuspiciousLoginAttempt(user_id={self.user_id}, reason={self.detection_reason})>"


class EmailConfirmationToken(Base):
    """Email confirmation tokens for suspicious login verification."""
    __tablename__ = "email_confirmation_tokens"
    
    token_id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    suspicious_login_id = Column(String(36), nullable=False)  # Link to suspicious login
    
    # Token secret sent via email
    token_secret = Column(String(64), unique=True, nullable=False)  # One-time use
    
    # Status tracking
    is_confirmed = Column(Boolean, default=False, nullable=False)  # True when user clicks link
    is_expired = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)  # 24 hours from creation
    confirmed_at = Column(DateTime, nullable=True)  # When user confirmed
    
    def __repr__(self):
        return f"<EmailConfirmationToken(token_id={self.token_id}, suspicious_login={self.suspicious_login_id})>"
