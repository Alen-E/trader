"""Authentication and JWT utilities."""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


JWT_SECRET = "your-secret-key-change-in-production"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRY_MINUTES = 15
REFRESH_TOKEN_EXPIRY_DAYS = 7

ph = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash password using Argon2.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password
    """
    return ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash.
    
    Args:
        password: Plain text password
        password_hash: Hashed password
        
    Returns:
        True if password matches
    """
    try:
        ph.verify(password_hash, password)
        return True
    except VerifyMismatchError:
        return False


def generate_jwt_tokens(user_id: str, email: str) -> Tuple[str, str]:
    """Generate access and refresh tokens.
    
    Args:
        user_id: User UUID
        email: User email
        
    Returns:
        Tuple of (access_token, refresh_token)
    """
    now = datetime.utcnow()
    
    # Access token
    access_payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRY_MINUTES),
        "type": "access",
    }
    access_token = jwt.encode(access_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    
    # Refresh token
    refresh_payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRY_DAYS),
        "type": "refresh",
    }
    refresh_token = jwt.encode(refresh_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    
    return access_token, refresh_token


def verify_jwt_token(token: str) -> Optional[dict]:
    """Verify and decode JWT token.
    
    Args:
        token: JWT token
        
    Returns:
        Decoded payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def generate_totp_secret() -> str:
    """Generate TOTP secret for 2FA.
    
    Returns:
        Base32 encoded secret
    """
    return pyotp.random_base32()


def verify_totp(secret: str, code: str) -> bool:
    """Verify TOTP code.
    
    Args:
        secret: TOTP secret
        code: 6-digit code
        
    Returns:
        True if code is valid
    """
    try:
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    except Exception:
        return False


def get_totp_provisioning_uri(email: str, secret: str) -> str:
    """Get provisioning URI for TOTP setup.
    
    Args:
        email: User email
        secret: TOTP secret
        
    Returns:
        Provisioning URI for QR code generation
    """
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=email, issuer_name="AI Trader")
