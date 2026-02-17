"""
Phase 0 Main FastAPI Application

Entry point for Phase 0 platform service.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from .core.config import get_config
from .core.logging import get_logger, configure_logging
from .core.exceptions import PlatformError
from .lifecycle.startup import startup_event
from .lifecycle.shutdown import shutdown_event
from .health.router import create_health_router
from .utils.ids import generate_correlation_id


# Global app instance
_app: FastAPI = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager.
    
    Handles startup and shutdown events.
    """
    await startup_event()
    yield
    await shutdown_event()


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        Configured FastAPI app
    """
    config = get_config()

    # Create app with lifespan
    app = FastAPI(
        title=config.SERVICE_NAME,
        version="0.1.0",
        environment=config.ENVIRONMENT,
        lifespan=lifespan,
    )

    # Add health router
    health_router = create_health_router()
    app.include_router(health_router)

    # Add exception handlers
    @app.exception_handler(PlatformError)
    async def platform_error_handler(request: Request, exc: PlatformError):
        """Handle Phase 0 platform errors."""
        return JSONResponse(
            status_code=exc.http_status,
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected errors."""
        logger = get_logger(__name__)
        logger.error(f"Unexpected error: {str(exc)}", exc_info=True)

        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "details": {},
            },
        )

    # Add middleware for correlation IDs
    @app.middleware("http")
    async def correlation_id_middleware(request: Request, call_next):
        """Add correlation ID to all requests."""
        correlation_id = request.headers.get("X-Correlation-Id")
        if not correlation_id:
            correlation_id = generate_correlation_id()

        # Store in request state
        request.state.correlation_id = correlation_id

        response = await call_next(request)
        response.headers["X-Correlation-Id"] = correlation_id

        return response

    return app


def get_app() -> FastAPI:
    """
    Get global FastAPI app instance.

    Returns:
        FastAPI application
    """
    global _app
    if _app is None:
        _app = create_app()
    return _app


# Create app instance for uvicorn to find
app = get_app()
