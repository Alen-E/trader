"""Authentication and JWT utilities."""

import os
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


# Load from environment - FAIL if missing to prevent insecure defaults
JWT_SECRET = os.getenv("JWT_SECRET_KEY")
JWT_REFRESH_SECRET = os.getenv("JWT_REFRESH_SECRET")
ACCESS_TOKEN_EXPIRY_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRY_MINUTES", "15"))
REFRESH_TOKEN_EXPIRY_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRY_DAYS", "7"))

# Validate secrets are set - fail startup if missing
if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise ValueError(
        "CRITICAL: JWT_SECRET_KEY must be set in environment and be at least 32 characters. "
        "This is required for secure token signing. Set in .env file."
    )

if not JWT_REFRESH_SECRET or len(JWT_REFRESH_SECRET) < 32:
    raise ValueError(
        "CRITICAL: JWT_REFRESH_SECRET must be set in environment and be at least 32 characters. "
        "This is required for secure refresh token signing. Set in .env file."
    )

JWT_ALGORITHM = "HS256"
ph = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash password using Argon2 with secure parameters.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password
    """
    # Argon2i with high security parameters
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


def hash_refresh_token(token: str) -> str:
    """Hash refresh token for secure storage.
    
    Args:
        token: Raw refresh token
        
    Returns:
        SHA256 hash of token
    """
    return hashlib.sha256(token.encode()).hexdigest()


def generate_jwt_tokens(
    user_id: str, 
    email: str, 
    role: str,
    token_version: int = 1
) -> Tuple[str, str]:
    """Generate access and refresh tokens.
    
    Args:
        user_id: User UUID
        email: User email
        role: User role (TRADER, ADMIN, etc)
        token_version: Token version for rotation
        
    Returns:
        Tuple of (access_token, refresh_token)
    """
    now = datetime.utcnow()
    
    # Access token - short-lived
    access_payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRY_MINUTES),
        "type": "access",
        "token_version": token_version,
    }
    access_token = jwt.encode(access_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    
    # Refresh token - long-lived
    refresh_payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRY_DAYS),
        "type": "refresh",
        "token_version": token_version,
    }
    refresh_token = jwt.encode(refresh_payload, JWT_REFRESH_SECRET, algorithm=JWT_ALGORITHM)
    
    return access_token, refresh_token


def verify_jwt_token(token: str, token_type: str = "access") -> Optional[dict]:
    """Verify and decode JWT token.
    
    Args:
        token: JWT token
        token_type: Expected token type (access or refresh)
        
    Returns:
        Decoded payload if valid, None otherwise
    """
    try:
        # Choose secret based on token type
        secret = JWT_REFRESH_SECRET if token_type == "refresh" else JWT_SECRET
        payload = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
        
        # Verify token type matches
        if payload.get("type") != token_type:
            return None
            
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def encode_jwt(payload: dict, secret: str = None, token_type: str = "access") -> str:
    """Encode custom JWT payload.
    
    Args:
        payload: Payload dictionary to encode
        secret: Secret key (uses default if None)
        token_type: Token type for secret selection
        
    Returns:
        Encoded JWT token
    """
    if secret is None:
        secret = JWT_REFRESH_SECRET if token_type == "refresh" else JWT_SECRET
    
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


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
