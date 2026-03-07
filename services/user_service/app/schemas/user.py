"""User Service Schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    """User registration request."""
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserLoginRequest(BaseModel):
    """User login request."""
    email: EmailStr
    password: str


class Verify2FARequest(BaseModel):
    """2FA verification request."""
    token: str  # JWT token from login
    code: str = Field(..., min_length=6, max_length=6)


class UserResponse(BaseModel):
    """User response."""
    user_id: str  # UUID stored as string for SQLite compatibility
    email: str
    role: str
    status: str
    kyc_status: str
    created_at: datetime
    last_login_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AuthTokenResponse(BaseModel):
    """Authentication token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TOTP2FASetupResponse(BaseModel):
    """TOTP 2FA setup response."""
    secret: str
    provisioning_uri: str
    message: str = "Scan QR code or enter secret in authenticator app"


class AdminUserListResponse(BaseModel):
    """Admin user list response."""
    users: list[UserResponse]
    total: int


class SessionInfoResponse(BaseModel):
    """Active session information."""
    session_id: str
    device_id: str
    device_name: str
    browser: str
    os: str
    ip_address: str
    location: str
    country_code: Optional[str]
    is_current: bool  # Is this the current session
    created_at: str  # ISO format
    last_activity_at: str  # ISO format
    expires_at: str  # ISO format


class ChangePasswordRequest(BaseModel):
    """Change password request."""
    old_password: str
    new_password: str = Field(..., min_length=8)


class SuspiciousLoginResponse(BaseModel):
    """Suspicious login alert response."""
    id: str
    user_id: str
    detection_reason: str
    severity: str
    ip_address: Optional[str]
    country_name: Optional[str]
    created_at: str
    user_confirmed_legitimate: Optional[bool]
