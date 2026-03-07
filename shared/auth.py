"""
JWT Authentication & Authorization Middleware

Provides:
- JWT token validation
- Role-based access control (RBAC)
- Service identity verification
- Request context enrichment
"""

from typing import Optional, List, Dict
from datetime import datetime, timedelta
import jwt
import logging
from functools import wraps

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# JWT Configuration
JWT_SECRET = "your-secret-key-change-in-production"  # TODO: Load from env
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Service secret for service-to-service auth
SERVICE_SECRET = "service-secret-change-in-production"  # TODO: Load from env


class TokenData(BaseModel):
    """JWT token payload."""
    user_id: str
    username: str
    email: str
    roles: List[str]  # e.g., ["trader", "premium_subscriber"]
    exp: datetime
    iat: datetime
    service: Optional[str] = None  # For service-to-service tokens


class ServiceAuth(BaseModel):
    """Service-to-service authentication."""
    service_name: str
    secret: str
    timestamp: datetime


def create_access_token(
    user_id: str,
    username: str,
    email: str,
    roles: List[str],
    expires_in_hours: int = JWT_EXPIRATION_HOURS
) -> str:
    """
    Create JWT access token.
    
    Args:
        user_id: User identifier
        username: Username
        email: User email
        roles: List of user roles
        expires_in_hours: Token expiration time
        
    Returns:
        JWT token string
    """
    now = datetime.utcnow()
    payload = {
        "user_id": user_id,
        "username": username,
        "email": email,
        "roles": roles,
        "iat": now,
        "exp": now + timedelta(hours=expires_in_hours)
    }
    
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token


def create_service_token(service_name: str) -> str:
    """
    Create service-to-service authentication token.
    
    Args:
        service_name: Name of the service
        
    Returns:
        JWT token for service
    """
    now = datetime.utcnow()
    payload = {
        "service": service_name,
        "iat": now,
        "exp": now + timedelta(hours=24)
    }
    
    token = jwt.encode(payload, SERVICE_SECRET, algorithm=JWT_ALGORITHM)
    return token


def verify_access_token(token: str) -> TokenData:
    """
    Verify and parse JWT access token.
    
    Args:
        token: JWT token string
        
    Returns:
        TokenData with user information
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        username = payload.get("username")
        email = payload.get("email")
        roles = payload.get("roles", [])
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user_id"
            )
        
        return TokenData(
            user_id=user_id,
            username=username,
            email=email,
            roles=roles,
            iat=datetime.fromtimestamp(payload.get("iat", 0)),
            exp=datetime.fromtimestamp(payload.get("exp", 0))
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )


def verify_service_token(token: str) -> Dict:
    """
    Verify service-to-service authentication token.
    
    Args:
        token: JWT token from service
        
    Returns:
        Service information
        
    Raises:
        HTTPException: If token is invalid
    """
    try:
        payload = jwt.decode(token, SERVICE_SECRET, algorithms=[JWT_ALGORITHM])
        service_name = payload.get("service")
        
        if service_name is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid service token"
            )
        
        return {
            "service_name": service_name,
            "iat": datetime.fromtimestamp(payload.get("iat", 0)),
            "exp": datetime.fromtimestamp(payload.get("exp", 0))
        }
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Service token has expired"
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid service token: {str(e)}"
        )


security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthCredentials = Depends(security)
) -> TokenData:
    """
    Dependency to extract and validate current user from request.
    
    Usage:
        @app.get("/protected")
        async def protected(user: TokenData = Depends(get_current_user)):
            return {"user_id": user.user_id}
    
    Args:
        credentials: HTTP Bearer credentials from request
        
    Returns:
        TokenData for current user
        
    Raises:
        HTTPException: If token is invalid
    """
    token = credentials.credentials
    return verify_access_token(token)


async def get_current_service(
    request: Request
) -> Dict:
    """
    Dependency to validate service-to-service request.
    
    Checks for X-Service-Token header.
    
    Args:
        request: HTTP request
        
    Returns:
        Service information
        
    Raises:
        HTTPException: If service token is invalid
    """
    token = request.headers.get("X-Service-Token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing service token"
        )
    
    return verify_service_token(token)


def require_role(required_roles: List[str]):
    """
    Dependency to enforce role-based access control.
    
    Usage:
        @app.get("/admin")
        async def admin_endpoint(user: TokenData = Depends(require_role(["admin"]))):
            return {"message": "Admin only"}
    
    Args:
        required_roles: List of roles required to access endpoint
        
    Returns:
        Dependency function
    """
    async def role_checker(user: TokenData = Depends(get_current_user)) -> TokenData:
        if not any(role in user.roles for role in required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {required_roles}"
            )
        return user
    
    return role_checker


def require_subscription_tier(min_tier: str):
    """
    Dependency to enforce subscription tier requirements.
    
    Tiers: free, premium, enterprise
    
    Args:
        min_tier: Minimum subscription tier required
        
    Returns:
        Dependency function
    """
    tier_rank = {"free": 0, "premium": 1, "enterprise": 2}
    
    async def tier_checker(user: TokenData = Depends(get_current_user)) -> TokenData:
        # Check if user has any subscription tier role
        user_tier_rank = 0
        for role in user.roles:
            if role in tier_rank:
                user_tier_rank = max(user_tier_rank, tier_rank[role])
        
        if tier_rank.get(min_tier, 0) > user_tier_rank:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient subscription tier. Required: {min_tier}"
            )
        return user
    
    return tier_checker

