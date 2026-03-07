"""User Service Main App."""

import logging
from datetime import datetime
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.routes import router
from app.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="User Service",
    description="Production-grade user & identity management",
    version="1.0.0"
)

# CORS - Restrict to frontend domain in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:9000",
        "http://127.0.0.1:9000",
        # Add production domain here
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Routes
app.include_router(router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "user_service",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


def get_app():
    """Get the app (for Uvicorn)."""
    return app


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    logger.info("User Service starting...")
    init_db()
    logger.info("Database initialized")


@app.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "user_service",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "user_service",
        "version": "1.0.0"
    }


# Global error handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with standardized format."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": exc.errors(),
            "message": "Validation error"
        }
    )


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests."""
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    return response


if __name__ == "__main__":
    import uvicorn
    # Port 8007 - User Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8007)
