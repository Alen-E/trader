"""Audit Service Main App."""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import router
from app.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Audit Service",
    description="Immutable audit and compliance logging",
    version="1.0.0"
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


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    logger.info("Audit Service starting...")
    init_db()
    logger.info("Database initialized")


@app.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "audit_service",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "audit_service",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    # Port 8600 - Audit Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8600)
