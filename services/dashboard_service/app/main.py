"""Dashboard Service - Main Application."""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import dashboard, positions, strategies, trades, risk

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Dashboard Service",
    description="User dashboard and strategy control API",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Routes
app.include_router(dashboard.router)
app.include_router(positions.router)
app.include_router(strategies.router)
app.include_router(trades.router)
app.include_router(risk.router)


@app.on_event("startup")
async def startup_event():
    """Startup event."""
    logger.info("Dashboard service starting...")


@app.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "dashboard_service",
        "version": "1.0.0"
    }


@app.get("/readiness")
async def readiness():
    """Readiness check."""
    return {
        "status": "ready",
        "service": "dashboard_service"
    }
