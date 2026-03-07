"""Frontend Service - Serves Web UI and handles client requests"""

import os
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AI Trader Frontend",
    description="Web UI for AI Trading Platform",
    version="1.0.0"
)

# CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (CSS, JS, etc.) if they exist
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "frontend",
        "version": "1.0.0"
    }

# Serve index.html
@app.get("/")
async def get_index():
    """Serve the main application HTML"""
    frontend_dir = Path(__file__).parent
    index_file = frontend_dir / "index.html"
    
    if index_file.exists():
        return FileResponse(index_file, media_type="text/html")
    else:
        raise HTTPException(status_code=404, detail="Frontend not found")

# Fallback routes - serve index.html for all other paths (SPA routing)
@app.get("/{full_path:path}")
async def catch_all(full_path: str):
    """Serve index.html for all routes (Single Page App routing)"""
    if not full_path.startswith("api/"):
        frontend_dir = Path(__file__).parent
        index_file = frontend_dir / "index.html"
        
        if index_file.exists():
            return FileResponse(index_file, media_type="text/html")
    
    raise HTTPException(status_code=404, detail="Not found")

# API proxy endpoints - forward requests to backend services
@app.api_route("/api/{path_name:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_api(path_name: str, request, authorization: str = Header(None)):
    """Proxy API requests to backend services"""
    
    # Map API paths to backend services
    service_map = {
        "users": "http://user-service:8000",
        "wallet": "http://wallet-service:8001",
        "data": "http://data-service:8002",
        "features": "http://feature-service:8003",
        "strategy": "http://strategy-service:8004",
        "execution": "http://execution-service:8005",
        "risk": "http://risk-service:8006",
        "accounting": "http://accounting-service:8008",
        "fee": "http://fee-service:8009",
        "audit": "http://audit-service:8010",
        "health": "http://health-service:8011",
        "backtest": "http://backtest-service:8012",
        "notify": "http://notification-service:8015",
    }
    
    # Get service name from path
    service_key = path_name.split("/")[0]
    service_url = service_map.get(service_key)
    
    if not service_url:
        raise HTTPException(status_code=404, detail=f"Service not found: {service_key}")
    
    try:
        # Build full URL
        full_url = f"{service_url}/api/{path_name}"
        
        # Prepare headers
        headers = {}
        if authorization:
            headers["Authorization"] = authorization
        
        # Forward request to backend service
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=request.method,
                url=full_url,
                headers=headers,
                json=await request.json() if request.method in ["POST", "PUT"] else None,
                params=request.query_params
            )
            
            return JSONResponse(
                status_code=response.status_code,
                content=response.json() if response.text else {}
            )
    
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Service unavailable: {service_key}")
    except Exception as e:
        logger.error(f"Proxy error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("FRONTEND_PORT", 3000)),
        log_level="info"
    )
