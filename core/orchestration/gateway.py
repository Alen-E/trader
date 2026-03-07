"""
API Gateway: Central entry point for the trading platform.

Responsibilities:
- Authentication & authorization
- Rate limiting
- Request validation
- Service routing
- Response aggregation
- Error handling
- Audit logging
"""

import time
import logging
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import wraps
import hashlib

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer

logger = logging.getLogger(__name__)


@dataclass
class RateLimitConfig:
    """Rate limiting configuration."""
    enabled: bool = True
    requests_per_second: int = 100
    requests_per_minute: int = 5000
    requests_per_hour: int = 100000
    burst_size: int = 10


@dataclass
class AuthConfig:
    """Authentication configuration."""
    enabled: bool = True
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    token_expiry_minutes: int = 60
    skip_paths: list = field(default_factory=lambda: ["/health", "/status"])


@dataclass
class GatewayConfig:
    """API Gateway configuration."""
    name: str = "TradingPlatformGateway"
    version: str = "1.0.0"
    debug: bool = False
    rate_limiting: RateLimitConfig = field(default_factory=RateLimitConfig)
    auth: AuthConfig = field(default_factory=AuthConfig)
    timeout_seconds: int = 30
    max_payload_size_mb: int = 10


class RateLimiter:
    """Token-bucket rate limiter."""
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.buckets: Dict[str, Dict[str, Any]] = {}
    
    def _get_or_create_bucket(self, client_id: str) -> Dict[str, Any]:
        """Get or create rate limit bucket for client."""
        if client_id not in self.buckets:
            self.buckets[client_id] = {
                "tokens": self.config.burst_size,
                "last_refill": datetime.now(),
                "second_count": 0,
                "minute_count": 0,
                "hour_count": 0,
                "second_start": datetime.now(),
                "minute_start": datetime.now(),
                "hour_start": datetime.now(),
            }
        return self.buckets[client_id]
    
    def is_allowed(self, client_id: str) -> tuple[bool, str]:
        """
        Check if request is allowed under rate limits.
        
        Returns:
            tuple[bool, str]: (allowed: bool, reason: str)
        """
        if not self.config.enabled:
            return True, "rate_limiting_disabled"
        
        bucket = self._get_or_create_bucket(client_id)
        now = datetime.now()
        
        # Reset counters if time windows passed
        if (now - bucket["second_start"]).total_seconds() > 1:
            bucket["second_count"] = 0
            bucket["second_start"] = now
        
        if (now - bucket["minute_start"]).total_seconds() > 60:
            bucket["minute_count"] = 0
            bucket["minute_start"] = now
        
        if (now - bucket["hour_start"]).total_seconds() > 3600:
            bucket["hour_count"] = 0
            bucket["hour_start"] = now
        
        # Check limits
        if bucket["second_count"] >= self.config.requests_per_second:
            return False, "rate_limit_exceeded_per_second"
        
        if bucket["minute_count"] >= self.config.requests_per_minute:
            return False, "rate_limit_exceeded_per_minute"
        
        if bucket["hour_count"] >= self.config.requests_per_hour:
            return False, "rate_limit_exceeded_per_hour"
        
        # Increment counters
        bucket["second_count"] += 1
        bucket["minute_count"] += 1
        bucket["hour_count"] += 1
        
        return True, "allowed"


class AuthenticationManager:
    """Manages authentication & authorization."""
    
    def __init__(self, config: AuthConfig):
        self.config = config
        self.security = HTTPBearer() if config.enabled else None
        self.valid_tokens: Dict[str, Dict[str, Any]] = {}
    
    def issue_token(self, user_id: str, permissions: list = None) -> str:
        """
        Issue authentication token for user.
        
        Args:
            user_id: User identifier
            permissions: List of permissions
            
        Returns:
            Token string
        """
        if not self.config.enabled:
            return "no_auth_required"
        
        token = hashlib.sha256(
            f"{user_id}:{datetime.now().isoformat()}".encode()
        ).hexdigest()
        
        self.valid_tokens[token] = {
            "user_id": user_id,
            "issued_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(minutes=self.config.token_expiry_minutes),
            "permissions": permissions or ["read", "write"],
        }
        
        return token
    
    def validate_token(self, token: str) -> tuple[bool, Optional[str]]:
        """
        Validate authentication token.
        
        Returns:
            tuple[bool, Optional[str]]: (valid: bool, user_id: Optional[str])
        """
        if not self.config.enabled:
            return True, "anonymous"
        
        if token not in self.valid_tokens:
            return False, None
        
        token_data = self.valid_tokens[token]
        
        if datetime.now() > token_data["expires_at"]:
            del self.valid_tokens[token]
            return False, None
        
        return True, token_data["user_id"]


class APIGateway:
    """
    Central API Gateway for the trading platform.
    
    Orchestrates:
    - Request validation
    - Authentication & authorization
    - Rate limiting
    - Service routing
    - Response formatting
    - Error handling
    - Audit logging
    """
    
    def __init__(self, config: GatewayConfig = None):
        self.config = config or GatewayConfig()
        self.rate_limiter = RateLimiter(self.config.rate_limiting)
        self.auth_manager = AuthenticationManager(self.config.auth)
        self.request_log: list = []
        self.service_routes: Dict[str, str] = {}
    
    def register_service(self, service_name: str, base_url: str) -> None:
        """
        Register a backend service for routing.
        
        Args:
            service_name: Name of service
            base_url: Base URL of service (e.g., http://localhost:8000)
        """
        self.service_routes[service_name] = base_url
        logger.info(f"Registered service: {service_name} -> {base_url}")
    
    def create_fastapi_app(self) -> FastAPI:
        """
        Create and configure FastAPI application with gateway middleware.
        
        Returns:
            Configured FastAPI application
        """
        app = FastAPI(
            title=self.config.name,
            version=self.config.version,
            debug=self.config.debug,
        )
        
        # Add gateway middleware
        @app.middleware("http")
        async def gateway_middleware(request: Request, call_next):
            # Extract client ID
            client_id = request.client.host if request.client else "unknown"
            
            # Record start time
            start_time = time.time()
            
            # Skip auth checks for certain paths
            if request.url.path not in self.config.auth.skip_paths:
                # Check authentication
                auth_header = request.headers.get("Authorization", "")
                if auth_header.startswith("Bearer "):
                    token = auth_header[7:]
                    valid, user_id = self.auth_manager.validate_token(token)
                    if not valid:
                        return JSONResponse(
                            status_code=401,
                            content={"detail": "Invalid authentication token"},
                        )
                    request.state.user_id = user_id
                elif self.config.auth.enabled:
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Authentication required"},
                    )
            
            # Check rate limits
            if not request.url.path.startswith("/health"):
                allowed, reason = self.rate_limiter.is_allowed(client_id)
                if not allowed:
                    logger.warning(f"Rate limit exceeded for {client_id}: {reason}")
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Rate limit exceeded", "reason": reason},
                    )
            
            # Process request
            response = await call_next(request)
            
            # Calculate request duration
            duration = time.time() - start_time
            
            # Log request
            self._log_request(
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration=duration,
                client_id=client_id,
            )
            
            # Add timing header
            response.headers["X-Process-Time"] = str(duration)
            
            return response
        
        # Health check endpoint
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": self.config.name,
                "version": self.config.version,
                "timestamp": datetime.now().isoformat(),
            }
        
        # Status endpoint
        @app.get("/status")
        async def status():
            return {
                "name": self.config.name,
                "version": self.config.version,
                "registered_services": list(self.service_routes.keys()),
                "rate_limiting_enabled": self.config.rate_limiting.enabled,
                "auth_enabled": self.config.auth.enabled,
                "timestamp": datetime.now().isoformat(),
            }
        
        return app
    
    def _log_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration: float,
        client_id: str,
    ) -> None:
        """Log request details."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_seconds": duration,
            "client_id": client_id,
        }
        self.request_log.append(log_entry)
        
        # Keep only last 10000 requests
        if len(self.request_log) > 10000:
            self.request_log = self.request_log[-10000:]
        
        logger.debug(f"Request: {method} {path} -> {status_code} ({duration:.3f}s)")
    
    def get_request_log(self) -> list:
        """Get recent request log."""
        return self.request_log.copy()
    
    def reset_rate_limits(self) -> None:
        """Reset all rate limit counters."""
        self.rate_limiter.buckets.clear()
        logger.info("Rate limit counters reset")
