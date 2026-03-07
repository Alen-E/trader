"""
PHASE 8.5: Security Middleware - Rate Limiting, Input Validation, Security Headers
"""

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
import logging
from datetime import datetime, timedelta
from typing import Dict, Tuple
import re

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    PHASE 8.5: Add security headers (Helmet-like protection).
    
    Adds security headers to all responses:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - X-XSS-Protection: 1; mode=block
    - Strict-Transport-Security: max-age=31536000
    - Content-Security-Policy: restrictive
    """
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        
        # XSS protection
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # HTTPS enforcement (30 days)
        response.headers["Strict-Transport-Security"] = "max-age=2592000; includeSubDomains"
        
        # CSP headers
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'"
        )
        
        # Disable referrer leaking
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    PHASE 8.5: Rate limiting per IP and per User.
    
    Limits:
    - Per IP: 1000 requests/minute
    - Per User: 5000 requests/hour
    """
    
    def __init__(self, app):
        super().__init__(app)
        # Format: {key: [(timestamp, ...), ...]}
        self.requests: Dict[str, list] = {}
        # Per IP: 1000 req/60s
        self.ip_limit = 1000
        self.ip_window = 60
        # Per user: 5000 req/3600s
        self.user_limit = 5000
        self.user_window = 3600
    
    def get_ip(self, request: Request) -> str:
        """Get client IP, accounting for proxies."""
        if "x-forwarded-for" in request.headers:
            return request.headers["x-forwarded-for"].split(",")[0].strip()
        return request.client.host if request.client else "unknown"
    
    def get_user_id(self, request: Request) -> str:
        """Extract user_id from request context."""
        if hasattr(request.state, "user_id"):
            return f"user:{request.state.user_id}"
        return None
    
    def check_rate_limit(
        self,
        key: str,
        max_requests: int,
        window_seconds: int
    ) -> Tuple[bool, int, int]:
        """Check if request is rate limited."""
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=window_seconds)
        
        if key not in self.requests:
            self.requests[key] = []
        
        # Clean old requests
        self.requests[key][:] = [
            ts for ts in self.requests[key]
            if ts > window_start
        ]
        
        count = len(self.requests[key])
        is_limited = count >= max_requests
        remaining = max(0, max_requests - count)
        
        if not is_limited:
            self.requests[key].append(now)
        else:
            # Calculate retry-after
            oldest = self.requests[key][0]
            retry_after = int((oldest - window_start).total_seconds()) + 1
            return True, remaining, retry_after
        
        return False, remaining, 0
    
    async def dispatch(self, request: Request, call_next):
        # Skip healthchecks and public endpoints
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        # Check IP rate limit
        ip = self.get_ip(request)
        ip_key = f"ip:{ip}"
        is_limited, _, retry = self.check_rate_limit(
            ip_key, self.ip_limit, self.ip_window
        )
        
        if is_limited:
            logger.warning(f"IP rate limit exceeded: {ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded"},
                headers={"Retry-After": str(retry)}
            )
        
        # Check user rate limit
        user_id = self.get_user_id(request)
        if user_id:
            is_limited, _, retry = self.check_rate_limit(
                user_id, self.user_limit, self.user_window
            )
            
            if is_limited:
                logger.warning(f"User rate limit exceeded: {user_id}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Rate limit exceeded"},
                    headers={"Retry-After": str(retry)}
                )
        
        response = await call_next(request)
        return response


class InputValidationMiddleware(BaseHTTPMiddleware):
    """
    PHASE 8.5: Input validation and sanitization.
    
    Prevents:
    - SQL injection attempts
    - Path traversal
    - Excessive header sizes
    - Invalid characters in paths
    """
    
    # Patterns to block
    SQL_INJECTION_PATTERN = re.compile(
        r"(\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b)",
        re.IGNORECASE
    )
    PATH_TRAVERSAL_PATTERN = re.compile(r"\.\/|\.\.\/|\.\.\\|\.\\")
    
    async def dispatch(self, request: Request, call_next):
        # Check path for traversal attempts
        if self.PATH_TRAVERSAL_PATTERN.search(request.url.path):
            logger.warning(f"Path traversal attempt: {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "Invalid path"}
            )
        
        # Check query parameters for SQL injection
        if request.url.query:
            if self.SQL_INJECTION_PATTERN.search(request.url.query):
                logger.warning(f"SQL injection attempt detected: {request.url.query}")
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Invalid query parameters"}
                )
        
        # Check header sizes (max 8KB total)
        header_size = sum(len(k) + len(v) for k, v in request.headers.items())
        if header_size > 8192:
            logger.warning(f"Excessive header size: {header_size} bytes")
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "Headers too large"}
            )
        
        response = await call_next(request)
        return response


class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    PHASE 8.2: Audit logging for sensitive operations.
    
    Logs:
    - All authentication operations
    - Trade executions
    - Risk parameter changes
    - Admin actions
    """
    
    # Sensitive endpoints that should be audited
    AUDIT_PATTERNS = [
        "/api/auth/",
        "/api/trades/",
        "/api/strategies/",
        "/api/risk/",
        "/api/admin/",
        "/api/wallet/withdraw",
        "/api/wallet/deposit",
    ]
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Check if this is an auditable endpoint
        should_audit = any(
            request.url.path.startswith(pattern)
            for pattern in self.AUDIT_PATTERNS
        )
        
        if should_audit:
            user_id = getattr(request.state, "user_id", "anonymous")
            ip_address = request.client.host if request.client else "unknown"
            
            # Log audit event
            logger.info(
                f"AUDIT: {request.method} {request.url.path} | "
                f"User: {user_id} | IP: {ip_address} | "
                f"Status: {response.status_code}"
            )
        
        return response


def add_security_middleware(app: FastAPI):
    """Add all security middleware to FastAPI app."""
    
    # Order matters - add in reverse execution order
    
    # 1. Audit logging (innermost - logs everything)
    app.add_middleware(AuditLoggingMiddleware)
    
    # 2. Input validation
    app.add_middleware(InputValidationMiddleware)
    
    # 3. Rate limiting
    app.add_middleware(RateLimitMiddleware)
    
    # 4. Trusted hosts
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[
            "localhost",
            "localhost:3000",
            "localhost:9000",
            "127.0.0.1",
            "*.example.com",  # Production domain
        ]
    )
    
    # 5. Security headers (outermost - adds headers to all responses)
    app.add_middleware(SecurityHeadersMiddleware)
    
    logger.info("Security middleware stack initialized")
