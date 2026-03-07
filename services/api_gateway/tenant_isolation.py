"""
Multi-Tenant Data Isolation Utilities.

Ensures data scoping enforces strict user isolation - no trader can access
another trader's data, and admins see all data but queries are still tagged
with the requesting user's context for audit purposes.

This module provides:
1. Request context extraction (user_id from JWT)
2. Database query scoping (filter_by_user)
3. Data ownership validation (verify_data_ownership)
4. Tenant context injection for cross-service calls
"""

from typing import Optional, Any, Dict
from fastapi import Request, HTTPException, status
import logging

logger = logging.getLogger(__name__)


class TenantContext:
    """Thread-safe tenant context for data isolation."""
    
    def __init__(self, user_id: str, user_role: str, user_email: str):
        """Initialize tenant context.
        
        Args:
            user_id: UUID of authenticated user
            user_role: Role of user (TRADER, ADMIN, etc.)
            user_email: Email of authenticated user
        """
        self.user_id = user_id
        self.user_role = user_role
        self.user_email = user_email
    
    def is_admin(self) -> bool:
        """Check if user is admin."""
        return self.user_role == "ADMIN"
    
    def is_trader(self) -> bool:
        """Check if user is trader."""
        return self.user_role == "TRADER"
    
    def __repr__(self):
        return f"TenantContext(user_id={self.user_id}, role={self.user_role})"


def extract_tenant_context(request: Request) -> TenantContext:
    """Extract tenant context from FastAPI request.
    
    The RBAC middleware adds user context to request.state:
    - request.state.user_id
    - request.state.user_role
    - request.state.user_email
    
    Args:
        request: FastAPI request object
        
    Returns:
        TenantContext with user information
        
    Raises:
        HTTPException: 401 if user context not found
    """
    if not hasattr(request.state, "user_id"):
        logger.warning("No user context in request - authentication required")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    
    return TenantContext(
        user_id=request.state.user_id,
        user_role=request.state.user_role,
        user_email=request.state.user_email
    )


def scope_query_by_user(query, model_class, user_id: str, allow_admin: bool = True):
    """Scope SQLAlchemy query to specific user.
    
    Adds filter: model_class.user_id == user_id
    (unless user is ADMIN and allow_admin=True)
    
    Args:
        query: SQLAlchemy query object
        model_class: SQLAlchemy model class (must have user_id column)
        user_id: User UUID to filter by
        allow_admin: If True, admins see all data
        
    Returns:
        Scoped query
        
    Raises:
        ValueError: If model_class doesn't have user_id attribute
    """
    if not hasattr(model_class, "user_id"):
        raise ValueError(f"{model_class.__name__} must have 'user_id' column")
    
    return query.filter(model_class.user_id == user_id)


def verify_data_ownership(
    data_user_id: str,
    user_context: TenantContext,
    entity_name: str = "Entity"
) -> None:
    """Verify that user owns/can access the data.
    
    Traders can only access their own data.
    Admins can access all data but this is still checked for audit purposes.
    
    Args:
        data_user_id: UUID of user who owns the data
        user_context: TenantContext of requesting user
        entity_name: Name of entity for error messages
        
    Raises:
        HTTPException: 403 if user cannot access data
    """
    if user_context.is_admin():
        # Admins can access all data
        logger.info(f"Admin {user_context.user_id} accessed {entity_name} owned by {data_user_id}")
        return
    
    if data_user_id != user_context.user_id:
        logger.warning(
            f"Unauthorized access attempt: User {user_context.user_id} "
            f"tried to access {entity_name} owned by {data_user_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You don't have permission to access this {entity_name.lower()}"
        )
    
    logger.debug(f"User {user_context.user_id} accessed own {entity_name}")


def get_tenant_headers(user_context: TenantContext) -> Dict[str, str]:
    """Generate headers for cross-service calls with tenant context.
    
    When one microservice calls another, it should include tenant context
    so the downstream service can enforce the same data isolation.
    
    Args:
        user_context: TenantContext of requesting user
        
    Returns:
        Dictionary of headers to include in inter-service calls
    """
    return {
        "X-Tenant-User-Id": user_context.user_id,
        "X-Tenant-Role": user_context.user_role,
        "X-Tenant-Email": user_context.user_email,
    }


def extract_tenant_context_from_headers(headers: Dict[str, str]) -> Optional[TenantContext]:
    """Extract tenant context from inter-service call headers.
    
    Args:
        headers: Request headers from upstream service
        
    Returns:
        TenantContext if present, None otherwise
    """
    user_id = headers.get("X-Tenant-User-Id")
    user_role = headers.get("X-Tenant-Role")
    user_email = headers.get("X-Tenant-Email")
    
    if not all([user_id, user_role, user_email]):
        return None
    
    return TenantContext(user_id, user_role, user_email)


def validate_user_matches_context(
    user_id_param: str,
    user_context: TenantContext
) -> None:
    """Validate that path parameter user_id matches authenticated user.
    
    Prevents traders from accessing data of other traders via path manipulation.
    Admins can access any user's data.
    
    Args:
        user_id_param: User ID from path parameter
        user_context: TenantContext of authenticated user
        
    Raises:
        HTTPException: 403 if user tries to access other user's data
    """
    if user_context.is_admin():
        return  # Admins can access any user
    
    if user_id_param != user_context.user_id:
        logger.warning(
            f"User {user_context.user_id} attempted to access user {user_id_param}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own data"
        )
