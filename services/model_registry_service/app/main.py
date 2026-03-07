"""Model Registry Service - Phase 9 Part 3

Manages:
- Model version storage
- Training and backtest metrics
- Deployment and rollback
- Model comparison
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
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


_model_registry: Optional['ModelRegistry'] = None


def get_model_registry() -> 'ModelRegistry':
    """Get global model registry instance."""
    if _model_registry is None:
        raise RuntimeError("Model registry not initialized")
    return _model_registry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan handler."""
    global _model_registry
    try:
        from app.registry.manager import ModelRegistry
        from app.db.database import init_database
        
        # Initialize database
        await init_database()
        
        # Initialize model registry
        _model_registry = ModelRegistry()
        logger.info("Model Registry Service started")
        
        yield
        
        logger.info("Model Registry Service stopped")
        
    except Exception as e:
        logger.error(f"Lifespan error: {e}")
        raise


app = FastAPI(
    title="Model Registry Service",
    description="Phase 9: Model version management and lifecycle",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add lifespan
app._lifespan_handler = lifespan


# Health endpoints
@app.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "model_registry_service",
        "version": "1.0.0"
    }


@app.get("/health/live")
async def health_live():
    """Liveness check."""
    return {"status": "alive", "service": "model_registry_service"}


@app.get("/health/ready")
async def health_ready():
    """Readiness check."""
    try:
        registry = get_model_registry()
        return {
            "status": "ready",
            "service": "model_registry_service",
            "registry_ready": registry is not None
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")


# Import routes
try:
    from app.api.routes import router
    app.include_router(router, prefix="/api/v1")
except ImportError as e:
    logger.warning(f"Could not import routes: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8017,
    )
