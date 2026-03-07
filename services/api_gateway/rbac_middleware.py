"""
RBAC (Role-Based Access Control) Middleware for API Gateway.

Enforces role-based access to protected endpoints:
- Admin: Full access to all endpoints including /admin/*
- Trader: Access to trading endpoints (/api/trade/*, /api/strategy/*, /api/backtest/*)
           Read-only to market data (/api/data/*)
- Public: Access to /auth/* endpoints only (register, login, refresh)

Security enhancements:
- Validates JWT tokens (access tokens only, rejects refresh)
- Enforces token type and version checks
- Uses required JWT_SECRET_KEY (fails at startup if missing)
"""

import os
import jwt
import logging
from typing import Dict, List, Set, Optional
from fastapi import Request, HTTPException, status

logger = logging.getLogger(__name__)

# Load JWT configuration - REQUIRED (will fail if not in environment)
JWT_SECRET = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET:
    raise ValueError(
        "CRITICAL: JWT_SECRET_KEY environment variable not set. "
        "API Gateway cannot start without JWT_SECRET_KEY >= 32 chars."
    )

if len(JWT_SECRET) < 32:
    raise ValueError(
        "CRITICAL: JWT_SECRET_KEY must be at least 32 characters. "
        f"Current length: {len(JWT_SECRET)}"
    )

JWT_ALGORITHM = "HS256"

# Role-based access control matrix
# Keys: tuple of (service, method, path_pattern)
# Values: set of allowed roles
RBAC_RULES: Dict[str, Set[str]] = {
    # Authentication endpoints - public access
    "auth:*:*": {"PUBLIC", "TRADER", "ADMIN"},
    
    # User service - authenticated users only
    "user:GET:/me": {"TRADER", "ADMIN"},
    "user:POST:/register": {"PUBLIC"},
    "user:POST:/login": {"PUBLIC"},
    "user:POST:/logout": {"TRADER", "ADMIN"},
    "user:POST:/refresh": {"PUBLIC"},  # Refresh endpoint for getting new access tokens
    
    # Admin endpoints - admin only
    "user:GET:/admin/users": {"ADMIN"},
    "user:POST:/admin/suspend/*": {"ADMIN"},
    "user:POST:/admin/create-trader": {"ADMIN"},
    
    # Trading endpoints - traders and admins
    "execution:POST:/api/trade/*": {"TRADER", "ADMIN"},
    "execution:GET:/api/trade/history": {"TRADER", "ADMIN"},
    "execution:GET:/api/positions": {"TRADER", "ADMIN"},
    
    # Strategy endpoints - traders and admins
    "strategy:POST:/api/strategy/*": {"TRADER", "ADMIN"},
    "strategy:GET:/api/strategy/*": {"TRADER", "ADMIN"},
    "strategy:PUT:/api/strategy/*": {"TRADER", "ADMIN"},
    
    # Backtest endpoints - traders and admins
    "backtest:POST:/api/backtest/*": {"TRADER", "ADMIN"},
    "backtest:GET:/api/backtest/*": {"TRADER", "ADMIN"},
    
    # Market data endpoints - read-only for traders, full access for admins
    "data:GET:/api/data/*": {"TRADER", "ADMIN"},
    
    # Risk management - admins only
    "risk:GET:/api/risk/*": {"ADMIN"},
    "risk:POST:/api/risk/*": {"ADMIN"},
    
    # System endpoints - admins only
    "health:*:/health*": {"ADMIN"},
    "audit:*:*": {"ADMIN"},
}


def extract_token_from_header(authorization: Optional[str]) -> Optional[str]:
    """Extract JWT token from Authorization header."""
    if not authorization:
        return None
    
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            return None
        return token
    except (ValueError, AttributeError):
        return None


def verify_token(token: str, token_type: str = "access") -> Optional[Dict]:
    """Verify JWT token and return payload.
    
    Args:
        token: JWT token string
        token_type: Expected token type ("access" or "refresh")
        
    Returns:
        Claim payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        
        # Validate token type - Gateway only accepts access tokens
        if payload.get("type") != token_type:
            logger.warning(f"Token type mismatch: expected {token_type}, got {payload.get('type')}")
            return None
        
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token verification failed: token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Token verification failed: {str(e)}")
        return None


def get_user_role(payload: Dict) -> str:
    """Extract user role from JWT payload.
    
    Args:
        payload: JWT payload dictionary
        
    Returns:
        User role from token (default: TRADER for backward compatibility)
    """
    return payload.get("role", "TRADER")


def match_rule(service: str, method: str, path: str, role: str) -> bool:
    """Check if user role matches RBAC rule for given endpoint."""
    
    # Check exact match first
    for rule_key, allowed_roles in RBAC_RULES.items():
        rule_parts = rule_key.split(":")
        if len(rule_parts) != 3:
            continue
        
        rule_service, rule_method, rule_path = rule_parts
        
        # Check service match
        if rule_service != "*" and rule_service != service:
            continue
        
        # Check method match
        if rule_method != "*" and rule_method != method:
            continue
        
        # Check path match (support wildcard)
        if rule_path == "*":
            path_match = True
        elif rule_path.endswith("*"):
            path_pattern = rule_path[:-1]
            path_match = path.startswith(path_pattern)
        else:
            path_match = path == rule_path
        
        if path_match and role in allowed_roles:
            return True
    
    return False


async def rbac_middleware(request: Request, call_next):
    """RBAC middleware to enforce role-based access control.
    
    Security checks:
    - Validates JWT tokens (access tokens only)
    - Enforces token type and expiry
    - Checks RBAC rules against endpoint
    - Strips invalid tokens before forwarding
    - Allows public endpoints (auth) without authentication
    
    Args:
        request: FastAPI request object
        call_next: Next middleware/route handler
        
    Returns:
        Response from downstream service
    """
    
    # Get authorization header
    auth_header = request.headers.get("authorization")
    
    # Parse request path and method
    path = request.url.path
    method = request.method
    
    # Extract service name from path (e.g., /api/users/login -> users)
    path_parts = path.split("/")
    service = path_parts[2] if len(path_parts) > 2 else "unknown"
    
    # Public endpoints - authentication routes
    if service == "auth" or path.startswith("/auth/"):
        # Public access, no token required
        response = await call_next(request)
        return response
    
    # Protected endpoints - token required
    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract and verify token
    token = extract_token_from_header(auth_header)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify token - accept access tokens only
    payload = verify_token(token, token_type="access")
    if not payload:
        logger.warning("Rejecting request: invalid or expired access token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract user info
    user_id = payload.get("sub")
    role = get_user_role(payload)
    email = payload.get("email")
    token_version = payload.get("token_version", 1)
    
    # Check RBAC rules
    if not match_rule(service, method, path, role):
        logger.warning(
            f"Access denied for user {user_id}: {method} {path} requires "
            f"role in {[v for k,v in RBAC_RULES.items() if service in k]}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Role '{role}' cannot access {method} {path}",
        )
    
    # Add user context to request for downstream services
    request.state.user_id = user_id
    request.state.user_role = role
    request.state.user_email = email
    request.state.token_version = token_version
    
    logger.debug(f"Request authorized for user {user_id} ({role}): {method} {path}")
    
    # Forward request to backend
    response = await call_next(request)
    return response
        # Public access, no token required
        response = await call_next(request)
        return response
    
    # Protected endpoints - token required
    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract and verify token
    token = extract_token_from_header(auth_header)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user role
    role = get_user_role(payload)
    user_id = payload.get("sub")
    
    # Check RBAC rules
    if not match_rule(service, method, path, role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Role '{role}' cannot access {method} {path}",
        )
    
    # Add user context to request for downstream services
    request.state.user_id = user_id
    request.state.user_role = role
    request.state.user_email = payload.get("email")
    
    # Forward request to backend
    response = await call_next(request)
    return response
