"""Auto-Retraining Scheduler - Phase 9 Part 6

Manages:
- Scheduled retraining jobs
- Model comparison and deployment
- Automatic improvement thresholds
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys
from pathlib import Path
from typing import Optional
import asyncio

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


_retraining_scheduler: Optional['RetrainingScheduler'] = None


def get_retraining_scheduler() -> 'RetrainingScheduler':
    """Get global retraining scheduler instance."""
    if _retraining_scheduler is None:
        raise RuntimeError("Retraining scheduler not initialized")
    return _retraining_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan handler."""
    global _retraining_scheduler
    try:
        from app.scheduler.manager import RetrainingScheduler
        from app.db.database import init_database
        
        # Initialize database
        await init_database()
        
        # Initialize scheduler
        _retraining_scheduler = RetrainingScheduler()
        
        # Start scheduler background tasks
        scheduler_task = asyncio.create_task(_retraining_scheduler.start())
        
        logger.info("Retraining Service started")
        
        yield
        
        # Shutdown scheduler
        await _retraining_scheduler.shutdown()
        
        logger.info("Retraining Service stopped")
        
    except Exception as e:
        logger.error(f"Lifespan error: {e}")
        raise


app = FastAPI(
    title="Retraining Service",
    description="Phase 9: Scheduled model retraining and auto-deployment",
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
        "service": "retraining_service",
        "version": "1.0.0"
    }


@app.get("/health/live")
async def health_live():
    """Liveness check."""
    return {"status": "alive", "service": "retraining_service"}


@app.get("/health/ready")
async def health_ready():
    """Readiness check."""
    try:
        scheduler = get_retraining_scheduler()
        return {
            "status": "ready",
            "service": "retraining_service",
            "scheduler_ready": scheduler is not None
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
        port=8019,
    )
