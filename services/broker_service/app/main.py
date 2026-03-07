"""Broker Service - Unified broker integration for order execution and account management

Phase 10: Real Broker Integration with Binance

Endpoints:
- POST   /broker/orders              Place order
- DELETE /broker/orders/{id}         Cancel order
- GET    /broker/orders/{id}         Order status
- GET    /broker/account             Account info
- GET    /broker/open-orders         Open orders
- GET    /broker/exchange-info       Exchange info
- GET    /broker/health              Health check
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.database import init_db
from app.routes import router

# Load environment
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ============================================================
# VALIDATION: Required Environment Variables
# ============================================================

def validate_env():
    """Ensure required environment variables are set.
    
    Raises:
        ValueError: If critical env var missing
    """
    required = ["BINANCE_API_KEY", "BINANCE_SECRET_KEY"]
    missing = [var for var in required if not os.getenv(var)]
    
    if missing:
        raise ValueError(f"Missing required env vars: {', '.join(missing)}")
    
    logger.info(f"✓ Broker service environment validated")
    logger.info(f"  - Testnet: {os.getenv('BINANCE_TESTNET', 'true')}")


# ============================================================
# LIFESPAN MANAGEMENT
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown.
    
    Yields:
        FastAPI app state
    """
    # Startup
    logger.info("=" * 60)
    logger.info("BROKER SERVICE STARTING")
    logger.info("=" * 60)
    
    try:
        validate_env()
        init_db()
        logger.info("✓ Database initialized")
        logger.info("✓ Broker service ready")
    except Exception as e:
        logger.error(f"✗ Startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("=" * 60)
    logger.info("BROKER SERVICE SHUTTING DOWN")
    logger.info("=" * 60)


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="Broker Service",
    description="Real broker integration for order execution",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(router)


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
async def root():
    """Service info.
    
    Returns:
        Service information
    """
    return {
        "service": "broker_service",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "openapi": "/openapi.json"
    }


@app.get("/info")
async def info():
    """Detailed service info.
    
    Returns:
        Service details
    """
    return {
        "name": "Broker Service",
        "description": "Unified broker integration for order execution",
        "version": "1.0.0",
        "phase": "Phase 10: Real Broker Integration",
        "brokers": ["binance", "bybit", "bitget"],
        "features": [
            "Order placement (market, limit, stop-loss, take-profit)",
            "Order cancellation and tracking",
            "Account synchronization",
            "Exchange information caching",
            "HMAC SHA256 signing",
            "Automatic retry with exponential backoff",
            "Testnet support",
            "Comprehensive audit logging"
        ],
        "endpoints": {
            "orders": {
                "POST /broker/orders": "Place order",
                "DELETE /broker/orders/{id}": "Cancel order",
                "GET /broker/orders/{id}": "Order status"
            },
            "account": {
                "GET /broker/account": "Account info and balances",
                "GET /broker/open-orders": "List open orders"
            },
            "exchange": {
                "GET /broker/exchange-info": "Exchange trading rules and precision"
            },
            "health": {
                "GET /broker/health": "Service health check"
            }
        },
        "security": {
            "api_keys": "From BINANCE_API_KEY, BINANCE_SECRET_KEY environment variables",
            "signing": "HMAC SHA256",
            "testnet": os.getenv("BINANCE_TESTNET", "true"),
            "key_logging": "Never - all keys loaded from environment only",
            "audit": "All operations logged with user_id, operation, timestamp"
        }
    }


@app.get("/health")
async def health():
    """Service health.
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "broker_service"
    }


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8011))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting broker service on {host}:{port}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=os.getenv("ENV", "production") == "development"
    )
