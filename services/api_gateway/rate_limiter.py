"""
Rate Limiting Middleware for API Gateway
Prevents abuse by limiting requests per user/IP
"""

from typing import Dict, Tuple
from datetime import datetime, timedelta
from fastapi import Request, HTTPException, status
import logging
import asyncio

logger = logging.getLogger(__name__)


class RateLimiter:
    """In-memory rate limiter (use Redis for production)."""
    
    def __init__(self):
        # Format: {key: [(timestamp, count), ...]}
        self.requests: Dict[str, list] = {}
        self.cleanup_task = None
    
    def get_key(self, request: Request) -> str:
        """Generate rate limit key from user_id or IP."""
        # Prefer user_id from auth context
        if "X-Tenant-User-Id" in request.headers:
            return f"user:{request.headers['X-Tenant-User-Id']}"
        
        # Fallback to IP address
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"
    
    def is_rate_limited(
        self,
        key: str,
        max_requests: int = 1000,
        window_seconds: int = 60
    ) -> Tuple[bool, int, int]:
        """Check if request should be rate limited.
        
        Args:
            key: Rate limit key (user_id or IP)
            max_requests: Maximum requests per window
            window_seconds: Time window in seconds
            
        Returns:
            Tuple of (is_limited, remaining_requests, retry_after_seconds)
        """
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=window_seconds)
        
        # Get or create request list
        if key not in self.requests:
            self.requests[key] = []
        
        request_list = self.requests[key]
        
        # Remove old requests outside the window
        request_list[:] = [
            ts for ts in request_list
            if ts > window_start
        ]
        
        # Check if rate limited
        current_count = len(request_list)
        is_limited = current_count >= max_requests
        
        if is_limited:
            # Calculate retry-after time
            oldest_request = request_list[0]
            retry_after = int((oldest_request - window_start).total_seconds()) + 1
            return True, 0, retry_after
        
        # Add current request
        request_list.append(now)
        remaining = max_requests - current_count - 1
        
        return False, remaining, 0


# Global rate limiter instance
rate_limiter = RateLimiter()

# Rate limiting configuration
RATE_LIMITS = {
    # Auth endpoints - stricter limits
    "/api/auth/login": (10, 60),        # 10 requests per minute
    "/api/auth/register": (5, 60),      # 5 requests per minute
    "/api/auth/refresh": (100, 60),     # 100 requests per minute
    
    # API endpoints - standard limits
    "/api/trade": (100, 60),            # 100 requests per minute
    "/api/strategy": (50, 60),          # 50 requests per minute
    "/api/data": (200, 60),             # 200 requests per minute
    "/api/backtest": (20, 60),          # 20 requests per minute
    
    # Default limit
    None: (1000, 60),                   # 1000 requests per minute
}


def get_rate_limit_config(path: str) -> Tuple[int, int]:
    """Get rate limit config for a path.
    
    Returns:
        Tuple of (max_requests, window_seconds)
    """
    # Check for exact match first
    if path in RATE_LIMITS:
        return RATE_LIMITS[path]
    
    # Check for prefix matches
    for prefix, config in RATE_LIMITS.items():
        if prefix and path.startswith(prefix):
            return config
    
    # Return default
    return RATE_LIMITS[None]


async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware.
    
    Limits requests per user (authenticated) or IP (unauthenticated).
    Different limits for different endpoints.
    """
    # Skip rate limiting for public endpoints like /health
    if request.url.path.startswith("/health") or request.url.path == "/":
        response = await call_next(request)
        return response
    
    # Get rate limit key and config
    key = rate_limiter.get_key(request)
    max_requests, window_seconds = get_rate_limit_config(request.url.path)
    
    # Check if rate limited
    is_limited, remaining, retry_after = rate_limiter.is_rate_limited(
        key,
        max_requests=max_requests,
        window_seconds=window_seconds
    )
    
    if is_limited:
        logger.warning(f"Rate limit exceeded for {key} on {request.url.path}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry after {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)}
        )
    
    # Process request
    response = await call_next(request)
    
    # Add rate limit headers
    response.headers["X-RateLimit-Limit"] = str(max_requests)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(
        (datetime.utcnow() + timedelta(seconds=window_seconds)).timestamp()
    )
    
    return response
