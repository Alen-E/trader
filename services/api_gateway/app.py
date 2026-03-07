"""
API Gateway - Central routing and authentication layer
Routes frontend requests to appropriate backend microservices
"""

import os
import logging
from typing import Optional, Dict
from fastapi import FastAPI, Request, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import json

from rbac_middleware import rbac_middleware
from rate_limiter import rate_limit_middleware

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AI Trader API Gateway",
    description="Central gateway for microservices routing",
    version="1.0.0"
)

# CORS - allow frontend to call API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# RBAC middleware - role-based access control
app.middleware("http")(rbac_middleware)

# Rate limiting middleware
app.middleware("http")(rate_limit_middleware)

# Security headers
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    
    # HSTS - HTTP Strict Transport Security
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    # X-Content-Type-Options - Prevent MIME sniffing
    response.headers["X-Content-Type-Options"] = "nosniff"
    
    # X-Frame-Options - Prevent clickjacking
    response.headers["X-Frame-Options"] = "DENY"
    
    # X-XSS-Protection - XSS Protection
    response.headers["X-XSS-Protection"] = "1; mode=block"
    
    # Content-Security-Policy
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
    
    # Referrer-Policy
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    
    # Permissions-Policy
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    
    return response

# Service registry
SERVICE_REGISTRY: Dict[str, str] = {
    "user": os.getenv("USER_SERVICE", "http://user-service:8000"),
    "wallet": os.getenv("WALLET_SERVICE", "http://wallet-service:8001"),
    "data": os.getenv("DATA_SERVICE", "http://data-service:8002"),
    "feature": os.getenv("FEATURE_SERVICE", "http://feature-service:8003"),
    "strategy": os.getenv("STRATEGY_SERVICE", "http://strategy-service:8004"),
    "execution": os.getenv("EXECUTION_SERVICE", "http://execution-service:8005"),
    "risk": os.getenv("RISK_SERVICE", "http://risk-service:8006"),
    "accounting": os.getenv("ACCOUNTING_SERVICE", "http://accounting-service:8008"),
    "fee": os.getenv("FEE_SERVICE", "http://fee-service:8009"),
    "audit": os.getenv("AUDIT_SERVICE", "http://audit-service:8010"),
    "health": os.getenv("HEALTH_SERVICE", "http://health-service:8011"),
    "backtest": os.getenv("BACKTEST_SERVICE", "http://backtest-service:8012"),
    "notify": os.getenv("NOTIFICATION_SERVICE", "http://notification-service:8015"),
}

# Health check endpoint
@app.get("/health")
async def health_check():
    """Gateway health check"""
    return {"status": "healthy", "service": "api_gateway"}

# Aggregate health endpoint
@app.get("/health/services")
async def health_services():
    """Check health of all backend services"""
    results = {}
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in SERVICE_REGISTRY.items():
            try:
                response = await client.get(f"{url}/health")
                results[name] = {
                    "status": "healthy" if response.status_code == 200 else "unhealthy",
                    "url": url
                }
            except Exception as e:
                results[name] = {
                    "status": "offline",
                    "url": url,
                    "error": str(e)
                }
    
    return results

# Main proxy - forward all /api/* requests to appropriate service
@app.api_route("/api/{service}/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_request(
    service: str,
    path: str,
    request: Request,
    authorization: Optional[str] = Header(None)
):
    """
    Proxy requests to backend services
    
    Example: /api/users/login -> user-service:8000/api/users/login
    """
    
    # Get service URL
    service_url = SERVICE_REGISTRY.get(service)
    if not service_url:
        raise HTTPException(status_code=404, detail=f"Service not found: {service}")
    
    # Build target URL
    target_url = f"{service_url}/api/{path}"
    
    try:
        # Prepare headers
        headers = {}
        if authorization:
            headers["Authorization"] = authorization
        
        # Add tenant context headers if available (from RBAC middleware)
        if hasattr(request.state, "user_id"):
            headers["X-Tenant-User-Id"] = request.state.user_id
            headers["X-Tenant-Role"] = request.state.user_role
            headers["X-Tenant-Email"] = request.state.user_email
        
        # Get request body if present
        body = None
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.json()
            except:
                body = None
        
        # Forward request to backend service
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                json=body,
                params=dict(request.query_params),
                follow_redirects=True
            )
            
            # Return response
            try:
                content = response.json()
            except:
                content = response.text
            
            return JSONResponse(
                status_code=response.status_code,
                content=content if isinstance(content, dict) else {"data": content}
            )
    
    except httpx.TimeoutException:
        logger.error(f"Timeout calling {service_url}")
        raise HTTPException(status_code=504, detail=f"Service timeout: {service}")
    
    except httpx.ConnectError:
        logger.error(f"Cannot connect to {service_url}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {service}")
    
    except Exception as e:
        logger.error(f"Proxy error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# Service discovery endpoint
@app.get("/services")
async def list_services():
    """List all available services"""
    return {
        "services": list(SERVICE_REGISTRY.keys()),
        "total": len(SERVICE_REGISTRY),
        "gateway": "api_gateway v1.0.0"
    }

# Request metrics endpoint (basic)
request_count = 0
error_count = 0

@app.get("/metrics")
async def metrics():
    """Basic metrics"""
    return {
        "total_requests": request_count,
        "total_errors": error_count,
        "uptime": "running"
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("GATEWAY_PORT", 9000))
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )
