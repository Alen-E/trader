"""User Service Schemas."""

from datetime import datetime
from typing import Optional
from uuid import UUID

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
    user_id: UUID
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
