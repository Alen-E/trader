"""Execution service FastAPI application (Phase 6)."""

from contextlib import asynccontextmanager
from datetime import datetime
import sys
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import config
from app.core.exceptions import ExecutionError
from app.api.routes import router, set_engine
from app.engine.execution_engine import ExecutionEngine
from app.brokers import PaperBroker

# Setup logging
logger = logging.getLogger(__name__)

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.insert(0, notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logger.warning("Notification service not available")
    notification_client = None


# Application startup/shutdown
start_time = datetime.utcnow()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context manager.

    Yields:
        None
    """
    # Startup
    print(f"Starting {config.SERVICE_NAME} in {config.EXECUTION_MODE} mode...")
    engine = ExecutionEngine(broker=PaperBroker(
        slippage_bps=config.PAPER_SLIPPAGE_BPS,
        fees_bps=config.PAPER_FEES_BPS,
        latency_ms=config.PAPER_LATENCY_MS,
        rejection_rate=config.PAPER_REJECTION_RATE,
    ))
    set_engine(engine)
    print(f"Execution engine initialized in {config.EXECUTION_MODE} mode")

    yield

    # Shutdown
    print(f"Shutting down {config.SERVICE_NAME}...")

def create_app() -> FastAPI:
    """Create FastAPI application.

    Returns:
        FastAPI application instance
    """
    app = FastAPI(
        title=config.SERVICE_NAME,
        description="Order execution service",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Middleware for request logging
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """Log HTTP requests.

        Args:
            request: HTTP request
            call_next: Next middleware

        Returns:
            Response
        """
        response = await call_next(request)
        return response

    # Exception handlers
    @app.exception_handler(ExecutionError)
    async def execution_error_handler(request: Request, exc: ExecutionError):
        """Handle execution errors.

        Args:
            request: HTTP request
            exc: ExecutionError

        Returns:
            JSON response
        """
        return JSONResponse(
            status_code=exc.http_status,
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle general exceptions.

        Args:
            request: HTTP request
            exc: Exception

        Returns:
            JSON response
        """
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": str(exc),
                "details": {},
            },
        )

    # Include routes
    app.include_router(router)

    # Health endpoint
    @app.get("/health/live")
    async def health_live() -> dict:
        """Liveness check.

        Returns:
            Status dict
        """
        return {
            "status": "alive",
            "service": config.SERVICE_NAME,
            "timestamp": datetime.utcnow().isoformat(),
        }

    @app.get("/health/ready")
    async def health_ready() -> dict:
        """Readiness check.

        Returns:
            Status dict
        """
        from app.api.routes import get_engine
        engine = get_engine()
        return {
            "status": "ready",
            "service": config.SERVICE_NAME,
            "engine": "initialized" if engine else "not_initialized",
            "timestamp": datetime.utcnow().isoformat(),
        }

    @app.get("/health")
    async def health() -> dict:
        """Overall health check.

        Returns:
            Health status
        """
        uptime = (datetime.utcnow() - start_time).total_seconds()
        return {
            "status": "healthy",
            "service": config.SERVICE_NAME,
            "environment": config.ENVIRONMENT,
            "mode": config.EXECUTION_MODE,
            "uptime_seconds": uptime,
            "timestamp": datetime.utcnow().isoformat(),
        }

    return app


# Application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=config.HOST,
        port=config.PORT,
        log_level=config.LOG_LEVEL.lower(),
    )
