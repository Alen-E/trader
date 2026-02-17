"""Wallet service FastAPI application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db, Base, engine
from app.routes import router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create tables on startup
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager."""
    logger.info("Starting wallet service...")
    init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down wallet service...")


app = FastAPI(
    title="Wallet Service",
    description="Manages user wallets, deposits, withdrawals, and balances",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "wallet_service",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "wallet_service",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    # Port 8008 - Wallet Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8008)
