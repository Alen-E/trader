"""
Multi-Tenant Data Scoping Utilities for Backend Services
Enforces automatic user-based data filtering across all services
"""

from typing import Optional, Dict, Any
from fastapi import Request, HTTPException, status
import logging

logger = logging.getLogger(__name__)


class UserContext:
    """User context extracted from request headers set by API Gateway."""
    
    def __init__(self, user_id: str, role: str, email: str):
        self.user_id = user_id
        self.role = role
        self.email = email
    
    @classmethod
    def from_request(cls, request: Request) -> 'UserContext':
        """Extract user context from request headers.
        
        Headers set by API Gateway RBAC middleware:
        - X-Tenant-User-Id: UUID of authenticated user
        - X-Tenant-Role: TRADER, ADMIN, COMPLIANCE
        - X-Tenant-Email: Email of authenticated user
        """
        user_id = request.headers.get("X-Tenant-User-Id")
        role = request.headers.get("X-Tenant-Role")
        email = request.headers.get("X-Tenant-Email")
        
        if not all([user_id, role, email]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing user context headers. Authentication required."
            )
        
        return cls(user_id=user_id, role=role, email=email)
    
    def is_admin(self) -> bool:
        """Check if user is admin."""
        return self.role == "ADMIN"
    
    def is_trader(self) -> bool:
        """Check if user is trader."""
        return self.role == "TRADER"
    
    def __repr__(self):
        return f"UserContext(user_id={self.user_id}, role={self.role})"


def scope_by_user(query, model_class, user_context: UserContext) -> Any:
    """
    Automatically scope database query to user.
    
    Traders see only their own data.
    Admins see all data but can optionally request specific user data.
    
    Args:
        query: SQLAlchemy query object
        model_class: Model class (must have user_id field)
        user_context: UserContext from request headers
        
    Returns:
        Scoped query
        
    Raises:
        ValueError: If model doesn't have user_id field
    """
    if not hasattr(model_class, "user_id"):
        raise ValueError(f"{model_class.__name__} must have 'user_id' column for multi-tenant support")
    
    # Traders can only see their own data
    if user_context.is_trader():
        return query.filter(model_class.user_id == user_context.user_id)
    
    # Admins see all data by default
    # (can be further filtered if needed)
    return query


def verify_data_ownership(data_user_id: str, user_context: UserContext, entity_type: str = "entity") -> None:
    """
    Verify that user can access the data.
    
    Args:
        data_user_id: User ID of data owner
        user_context: UserContext from request
        entity_type: Type of entity for error messages
        
    Raises:
        HTTPException 403: If user cannot access data
    """
    # Admins can access all data
    if user_context.is_admin():
        logger.debug(f"Admin {user_context.user_id} accessed {entity_type} of user {data_user_id}")
        return
    
    # Traders can only access their own data
    if data_user_id != user_context.user_id:
        logger.warning(
            f"Unauthorized access: User {user_context.user_id} ({user_context.role}) "
            f"tried to access {entity_type} of user {data_user_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You don't have permission to access this {entity_type}"
        )


def extract_user_id_from_headers(request: Request) -> str:
    """Extract user_id from request headers set by API Gateway.
    
    Args:
        request: FastAPI request
        
    Returns:
        User ID as string
        
    Raises:
        HTTPException 401: If user_id not in headers
    """
    user_id = request.headers.get("X-Tenant-User-Id")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User authentication required"
        )
    
    return user_id


def inject_user_id_to_data(data: Dict[str, Any], user_context: UserContext) -> Dict[str, Any]:
    """
    Automatically inject user_id into request data for create/update operations.
    
    Ensures that users cannot create data for other users by manipulating request body.
    
    Args:
        data: Request data dictionary
        user_context: UserContext from request
        
    Returns:
        Data with user_id injected
    """
    # Always set/override user_id to match authenticated user (traders only)
    if user_context.is_trader():
        data['user_id'] = user_context.user_id
    # Admins can specify user_id manually
    elif not user_context.is_admin():
        data['user_id'] = user_context.user_id
    
    return data


def log_access(user_context: UserContext, action: str, entity_type: str, entity_id: str = None):
    """
    Log data access for audit purposes.
    
    Args:
        user_context: UserContext from request
        action: Action performed (CREATE, READ, UPDATE, DELETE)
        entity_type: Type of entity
        entity_id: ID of entity (optional)
    """
    log_msg = f"[AUDIT] {action} {entity_type}"
    if entity_id:
        log_msg += f" {entity_id}"
    log_msg += f" by user {user_context.user_id} ({user_context.role})"
    
    logger.info(log_msg)
