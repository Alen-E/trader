"""Dependency Injection for Dashboard Service."""

import logging
import os
from typing import Optional
from datetime import datetime, timedelta
import jwt
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)

# ========================================================================
# DATABASE SETUP
# ========================================================================

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://user:password@localhost/ai_trader"
)

# Create engine and session factory
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """
    Get database session.
    Dependency for FastAPI routes to get DB connection.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ========================================================================
# AUTHENTICATION & AUTHORIZATION
# ========================================================================

JWT_SECRET = os.getenv("JWT_SECRET", "your-super-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24


def decode_token(token: str) -> dict:
    """
    Decode and validate JWT token.
    
    Args:
        token: JWT token from Authorization header
    
    Returns:
        Decoded token payload
    
    Raises:
        HTTPException if token is invalid
    """
    try:
        # Remove "Bearer " prefix if present
        if token.startswith("Bearer "):
            token = token[7:]
        
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        raise HTTPException(status_code=401, detail="Token has expired")
    
    except jwt.InvalidTokenError:
        logger.warning("Invalid token")
        raise HTTPException(status_code=401, detail="Invalid token")


def get_current_user(authorization: str = Header(...)) -> str:
    """
    Extract and validate current user from Authorization header.
    
    Args:
        authorization: Authorization header (Bearer <token>)
    
    Returns:
        User ID
    
    Raises:
        HTTPException if token is invalid or missing
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    try:
        payload = decode_token(authorization)
        user_id = payload.get("sub")  # subject claim contains user_id
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token format")
        
        return user_id
    
    except Exception as e:
        logger.error(f"Error extracting current user: {str(e)}")
        raise HTTPException(status_code=401, detail="Unauthorized")


def get_user_from_token(authorization: str = Header(...)) -> dict:
    """
    Extract full user info from token.
    
    Args:
        authorization: Authorization header
    
    Returns:
        User data from token
    """
    try:
        payload = decode_token(authorization)
        return {
            "user_id": payload.get("sub"),
            "email": payload.get("email"),
            "roles": payload.get("roles", []),
            "kyc_verified": payload.get("kyc_verified", False)
        }
    except Exception as e:
        logger.error(f"Error getting user from token: {str(e)}")
        raise HTTPException(status_code=401, detail="Unauthorized")


# ========================================================================
# ROLE-BASED ACCESS CONTROL
# ========================================================================

ROLE_PERMISSIONS = {
    "USER": {
        "view_dashboard",
        "view_positions",
        "view_strategies",
        "view_trades",
        "view_risk",
        "control_strategies",  # Can toggle, adjust allocation, etc.
    },
    "PREMIUM": {
        "view_dashboard",
        "view_positions",
        "view_strategies",
        "view_trades",
        "view_risk",
        "control_strategies",
        "advanced_analytics",
        "export_data",
    },
    "ADMIN": {
        "view_dashboard",
        "view_positions",
        "view_strategies",
        "view_trades",
        "view_risk",
        "control_strategies",
        "advanced_analytics",
        "export_data",
        "view_all_users",
        "manage_users",
        "manage_risk_limits",
    }
}


def enforce_rbac(
    required_permission: str,
    authorization: str = Header(...)
) -> dict:
    """
    Enforce Role-Based Access Control.
    
    Args:
        required_permission: Permission to check (e.g., 'view_dashboard')
        authorization: Authorization header
    
    Returns:
        User data if authorized
    
    Raises:
        HTTPException if not authorized
    """
    try:
        user = get_user_from_token(authorization)
        user_roles = user.get("roles", [])
        
        # Check if any of user's roles have the required permission
        has_permission = False
        for role in user_roles:
            permissions = ROLE_PERMISSIONS.get(role, set())
            if required_permission in permissions:
                has_permission = True
                break
        
        if not has_permission:
            logger.warning(f"User {user.get('user_id')} lacks permission {required_permission}")
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions for {required_permission}"
            )
        
        return user
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error enforcing RBAC: {str(e)}")
        raise HTTPException(status_code=403, detail="Access denied")


# ========================================================================
# DEPENDENCY FACTORY FUNCTIONS
# ========================================================================

def require_permission(permission: str):
    """
    Factory to create a dependency that enforces a specific permission.
    
    Usage in route:
        @router.get("/endpoint")
        async def my_route(
            user=Depends(require_permission("view_dashboard"))
        ):
            ...
    
    Args:
        permission: Permission to require
    
    Returns:
        Dependency function
    """
    async def permission_dependency(authorization: str = Header(...)):
        return enforce_rbac(permission, authorization)
    
    return permission_dependency


def require_role(role: str):
    """
    Factory to create a dependency that requires a specific role.
    
    Usage in route:
        @router.get("/endpoint")
        async def my_route(
            user=Depends(require_role("ADMIN"))
        ):
            ...
    
    Args:
        role: Role to require
    
    Returns:
        Dependency function
    """
    async def role_dependency(authorization: str = Header(...)):
        user = get_user_from_token(authorization)
        
        if role not in user.get("roles", []):
            raise HTTPException(
                status_code=403,
                detail=f"This endpoint requires {role} role"
            )
        
        return user
    
    return role_dependency


# ========================================================================
# RATE LIMITING (Placeholder)
# ========================================================================

def check_rate_limit(user_id: str) -> bool:
    """
    Check if user has exceeded rate limit.
    
    Args:
        user_id: User ID
    
    Returns:
        True if within limits, False if rate limited
    
    TODO: Implement actual rate limiting using Redis or in-memory cache
    """
    # TODO: Implement using redis or in-memory cache
    # For now, allow all requests
    return True


# ========================================================================
# AUDIT LOGGING
# ========================================================================

def log_action(
    db: Session,
    user_id: str,
    action: str,
    resource: str,
    details: dict = None
):
    """
    Log user action for audit trail.
    
    Args:
        db: Database session
        user_id: User ID
        action: Action name (e.g., "TOGGLE_STRATEGY")
        resource: Resource affected (e.g., "strategy_001")
        details: Additional details
    
    TODO: Implement audit log storage in database
    """
    logger.info(
        f"User {user_id} performed {action} on {resource}: {details}"
    )
    # TODO: Store in audit_logs table


# ========================================================================
# SERVICE DISCOVERY (Placeholder)
# ========================================================================

SERVICES = {
    "wallet_service": os.getenv("WALLET_SERVICE_URL", "http://localhost:8001"),
    "accounting_service": os.getenv("ACCOUNTING_SERVICE_URL", "http://localhost:8002"),
    "fee_service": os.getenv("FEE_SERVICE_URL", "http://localhost:8003"),
    "strategy_service": os.getenv("STRATEGY_SERVICE_URL", "http://localhost:8004"),
    "execution_service": os.getenv("EXECUTION_SERVICE_URL", "http://localhost:8005"),
    "risk_service": os.getenv("RISK_SERVICE_URL", "http://localhost:8006"),
}


def get_service_url(service_name: str) -> Optional[str]:
    """
    Get service URL from discovery.
    
    Args:
        service_name: Service name
    
    Returns:
        Service URL or None if not found
    """
    return SERVICES.get(service_name)


# ========================================================================
# SERVICE INTEGRATION HELPERS
# ========================================================================

async def get_wallet_balance(user_id: str) -> dict:
    """
    Get user's wallet balance from wallet service.
    
    Args:
        user_id: User ID
    
    Returns:
        Wallet balance info
    
    TODO: Implement actual HTTP call to wallet service
    """
    # TODO: Call wallet_service/api/v1/wallet/{user_id}
    return {
        "total_balance": 100000.00,
        "available_balance": 54500.00,
        "reserved_balance": 45500.00
    }


async def get_user_positions(user_id: str) -> list:
    """
    Get user's open positions from execution service.
    
    Args:
        user_id: User ID
    
    Returns:
        List of positions
    
    TODO: Implement actual HTTP call to execution service
    """
    # TODO: Call execution_service/api/v1/positions?user_id={user_id}
    return []


async def get_strategy_performance(user_id: str, strategy_id: str) -> dict:
    """
    Get strategy performance metrics from strategy service.
    
    Args:
        user_id: User ID
        strategy_id: Strategy ID
    
    Returns:
        Strategy performance
    
    TODO: Implement actual HTTP call to strategy service
    """
    # TODO: Call strategy_service/api/v1/strategies/{strategy_id}/performance
    return {}


async def get_user_trades(user_id: str, limit: int = 50) -> list:
    """
    Get user's trade history from execution service.
    
    Args:
        user_id: User ID
        limit: Number of trades to fetch
    
    Returns:
        List of trades
    
    TODO: Implement actual HTTP call to execution service
    """
    # TODO: Call execution_service/api/v1/trades?user_id={user_id}&limit={limit}
    return []


async def get_risk_metrics(user_id: str) -> dict:
    """
    Get user's risk metrics from risk service.
    
    Args:
        user_id: User ID
    
    Returns:
        Risk metrics
    
    TODO: Implement actual HTTP call to risk service
    """
    # TODO: Call risk_service/api/v1/metrics?user_id={user_id}
    return {
        "daily_loss_used": 0.0,
        "daily_loss_limit": 5000.0,
        "margin_usage_percent": 0.0,
        "liquidation_buffer": 100000.0,
        "risk_level": "LOW"
    }
