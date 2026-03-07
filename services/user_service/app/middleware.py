"""JWT middleware and dependency injection for protected routes."""

import logging
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from sqlalchemy.orm import Session

from app.auth.jwt import verify_jwt_token
from app.models import User, UserRole, UserStatus, RefreshToken
from app.database import get_db

logger = logging.getLogger(__name__)
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Dependency to extract and verify JWT token.
    
    Validates:
    - Token is valid and not expired
    - Token is an access token (not refresh)
    - Token version matches user's current version (allows invalidation)
    - User exists and is not suspended/locked
    
    Args:
        credentials: Bearer token from Authorization header
        db: Database session
        
    Returns:
        Authenticated User object
        
    Raises:
        HTTPException: 401 if token invalid, 403 if user suspended/locked
    """
    token = credentials.credentials
    
    # Verify JWT - must be access token
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        logger.warning("Auth failed: invalid or expired token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from DB
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        logger.warning(f"Auth failed: user not found {user_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check token version - if user incremented version, old tokens are invalid
    token_version = payload.get("token_version", 1)
    if token_version != user.token_version:
        logger.warning(f"Auth failed: token version mismatch for {user_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is no longer valid",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check user status
    if user.status == UserStatus.SUSPENDED:
        logger.warning(f"Auth failed: user suspended {user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account suspended",
        )
    
    if user.status == UserStatus.LOCKED:
        logger.warning(f"Auth failed: user locked {user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account locked",
        )
    
    return user


def require_role(*required_roles: UserRole):
    """Dependency factory to enforce RBAC.
    
    Args:
        required_roles: One or more UserRole values required
        
    Returns:
        Dependency function that checks user has one of the required roles
        
    Example:
        @router.get("/admin-only")
        async def admin_endpoint(user: User = Depends(require_role(UserRole.ADMIN))):
            ...
    """
    async def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in required_roles:
            logger.warning(
                f"Access denied for user {user.user_id}: required {required_roles}, got {user.role}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {', '.join(r.value for r in required_roles)}"
            )
        return user
    
    return role_checker


def optional_auth(
    credentials: Optional[HTTPAuthCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Optional authentication - returns user if valid token provided, None otherwise.
    
    Args:
        credentials: Optional bearer token from Authorization header
        db: Database session
        
    Returns:
        User object if valid token, None otherwise
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    
    # Verify token
    payload = verify_jwt_token(token, token_type="access")
    if not payload:
        return None
    
    # Get user and check version
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    
    if not user:
        return None
    
    # Check token version
    token_version = payload.get("token_version", 1)
    if token_version != user.token_version:
        return None
    
    return user
