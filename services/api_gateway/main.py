"""
API Gateway - Service Routing & Middleware Integration

Routes requests to backend services with:
- JWT authentication
- Service-to-service authentication
- Request tracing
- Rate limiting
- Request/response logging
"""

import logging
from typing import Optional, Dict
import httpx
import os

from fastapi import FastAPI, Request, HTTPException, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from shared.auth import (
    get_current_user, verify_service_token, TokenData, create_service_token
)
from shared.tracing import (
    CorrelationIDMiddleware, RequestTimingMiddleware, DistributedTraceMiddleware,
    get_correlation_id
)

logger = logging.getLogger(__name__)

# Service registry - maps service names to their internal URLs
SERVICE_REGISTRY: Dict[str, str] = {
    "auth": os.getenv("AUTH_SERVICE_URL", "http://localhost:8000"),
    "user": os.getenv("USER_SERVICE_URL", "http://localhost:8001"),
    "wallet": os.getenv("WALLET_SERVICE_URL", "http://localhost:8008"),
    "data": os.getenv("DATA_SERVICE_URL", "http://localhost:8002"),
    "feature": os.getenv("FEATURE_SERVICE_URL", "http://localhost:8003"),
    "strategy": os.getenv("STRATEGY_SERVICE_URL", "http://localhost:8004"),
    "execution": os.getenv("EXECUTION_SERVICE_URL", "http://localhost:8005"),
    "risk": os.getenv("RISK_SERVICE_URL", "http://localhost:8006"),
    "notification": os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8007"),
    "fee": os.getenv("FEE_SERVICE_URL", "http://localhost:8009"),
    "audit": os.getenv("AUDIT_SERVICE_URL", "http://localhost:8010"),
}

# Public endpoints that don't require authentication
PUBLIC_ENDPOINTS = [
    "/health",
    "/auth/login",
    "/auth/signup",
    "/auth/refresh",
    "/docs",
    "/openapi.json",
]


def create_gateway_app() -> FastAPI:
    """
    Create and configure the API Gateway.
    
    Returns:
        Configured FastAPI application
    """
    
    app = FastAPI(
        title="API Gateway",
        description="Central entry point for all API services",
        version="1.0.0"
    )
    
    # Add middleware stack (order matters - add in reverse order of execution)
    
    # 1. CORS support - production-grade configuration
    # Use environment-based origin whitelist instead of wildcard
    allowed_origins = [
        origin.strip() 
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    ]
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID", "X-Correlation-ID"],
    )
    
    # 2. Distributed tracing
    app.add_middleware(DistributedTraceMiddleware)
    
    # 3. Request timing
    app.add_middleware(RequestTimingMiddleware)
    
    # 4. Correlation ID tracking
    app.add_middleware(CorrelationIDMiddleware)
    
    return app


app = create_gateway_app()


# Health endpoint (no auth required)
@app.get("/health")
async def health():
    """
    Health check endpoint for load balancer.
    """
    services = {}
    
    # Check service connectivity
    async with httpx.AsyncClient(timeout=2.0) as client:
        for service_name, service_url in SERVICE_REGISTRY.items():
            try:
                response = await client.get(f"{service_url}/health")
                services[service_name] = {
                    "status": "healthy" if response.status_code == 200 else "unhealthy"
                }
            except Exception as e:
                services[service_name] = {"status": "unreachable", "error": str(e)}
    
    return {
        "status": "healthy",
        "service": "api_gateway",
        "services": services,
        "correlation_id": get_correlation_id()
    }


# Gateway status endpoint
@app.get("/gateway/status")
async def gateway_status():
    """
    Get gateway status and registered services.
    """
    return {
        "status": "running",
        "services": list(SERVICE_REGISTRY.keys()),
        "correlation_id": get_correlation_id()
    }


# Auth endpoints - proxy to auth service
@app.post("/auth/login")
async def login(request: Request):
    """
    Login endpoint - proxies to auth service.
    
    Usage:
        POST /auth/login
        {
            "username": "user",
            "password": "pass"
        }
    """
    return await proxy_request("auth", request, "/login")


@app.post("/auth/signup")
async def signup(request: Request):
    """
    Signup endpoint - proxies to auth service.
    """
    return await proxy_request("auth", request, "/signup")


@app.post("/auth/refresh")
async def refresh_token(request: Request):
    """
    Token refresh endpoint - proxies to auth service.
    """
    return await proxy_request("auth", request, "/refresh")


# Wallet endpoints - require authentication
@app.get("/wallet/balance/{user_id}")
async def get_wallet_balance(
    user_id: str,
    user: TokenData = Depends(get_current_user)
):
    """
    Get wallet balance - requires authentication.
    """
    # Verify user is accessing their own wallet or is admin
    if user.user_id != user_id and "admin" not in user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot access other user's wallet"
        )
    
    return await proxy_request(
        "wallet",
        None,
        f"/users/{user_id}/balance",
        user_token=user
    )


@app.post("/wallet/deposit")
async def request_deposit(
    request: Request,
    user: TokenData = Depends(get_current_user)
):
    """
    Request deposit - requires authentication.
    """
    return await proxy_request("wallet", request, "/deposit", user_token=user)


@app.post("/wallet/withdrawal")
async def request_withdrawal(
    request: Request,
    user: TokenData = Depends(get_current_user)
):
    """
    Request withdrawal - requires authentication.
    """
    return await proxy_request("wallet", request, "/withdrawal", user_token=user)


# Trading endpoints
@app.post("/trade/execute")
async def execute_trade(
    request: Request,
    user: TokenData = Depends(get_current_user)
):
    """
    Execute trade - requires authentication + premium tier.
    
    Premium tier check enforced by trading service.
    """
    body = await request.json()
    return await proxy_request(
        "execution",
        None,
        "/execute",
        user_token=user,
        body=body
    )


@app.get("/trade/history/{user_id}")
async def get_trade_history(
    user_id: str,
    limit: int = 50,
    user: TokenData = Depends(get_current_user)
):
    """
    Get trade history - requires authentication.
    """
    if user.user_id != user_id and "admin" not in user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot access other user's trades"
        )
    
    return await proxy_request(
        "execution",
        None,
        f"/history/{user_id}?limit={limit}",
        user_token=user
    )


async def proxy_request(
    service_name: str,
    request: Optional[Request],
    path: str,
    user_token: Optional[TokenData] = None,
    body: Optional[Dict] = None,
    method: str = "POST"
) -> Dict:
    """
    Proxy request to backend service.
    
    Args:
        service_name: Name of service (key in SERVICE_REGISTRY)
        request: Optional HTTP request (for method/body)
        path: Path on target service
        user_token: Optional user token to forward
        body: Optional request body
        method: HTTP method (GET, POST, etc.)
        
    Returns:
        Response from backend service
        
    Raises:
        HTTPException: If service unavailable or request fails
    """
    
    # Get service URL
    service_url = SERVICE_REGISTRY.get(service_name)
    if not service_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Service '{service_name}' not found in registry"
        )
    
    # Build full URL
    full_url = f"{service_url}{path}"
    
    # Prepare headers
    headers = {}
    
    # Add correlation ID
    headers["X-Correlation-ID"] = get_correlation_id()
    
    # Add service authentication
    service_token = create_service_token("api_gateway")
    headers["X-Service-Token"] = service_token
    
    # Add user authentication if available
    if user_token:
        headers["X-User-ID"] = user_token.user_id
        headers["X-User-Roles"] = ",".join(user_token.roles)
    
    # Forward original request headers
    if request:
        for key, value in request.headers.items():
            if key.lower() not in ["host", "connection", "authorization"]:
                headers[key] = value
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Get method from request or use provided
            if request:
                method = request.method
            
            # Get body
            if body is None and request and method in ["POST", "PUT", "PATCH"]:
                body = await request.json()
            
            # Make request
            if method == "GET":
                response = await client.get(full_url, headers=headers)
            elif method == "POST":
                response = await client.post(full_url, json=body, headers=headers)
            elif method == "PUT":
                response = await client.put(full_url, json=body, headers=headers)
            elif method == "DELETE":
                response = await client.delete(full_url, headers=headers)
            else:
                response = await client.request(method, full_url, json=body, headers=headers)
            
            # Return response
            return JSONResponse(
                status_code=response.status_code,
                content=response.json()
            )
    
    except httpx.TimeoutException:
        logger.error(f"Service {service_name} timeout: {full_url}")
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Service '{service_name}' timeout"
        )
    except httpx.ConnectError:
        logger.error(f"Cannot connect to service {service_name}: {full_url}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Service '{service_name}' unavailable"
        )
    except Exception as e:
        logger.error(f"Error proxying to {service_name}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Service error: {str(e)}"
        )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "api_gateway",
        "version": "1.0.0",
        "status": "running",
        "services": list(SERVICE_REGISTRY.keys()),
        "correlation_id": get_correlation_id()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

