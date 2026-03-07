"""Drift Detection Service - Phase 9 Part 5

Monitors model performance drift in live trading:
- Compares live metrics vs backtest metrics
- Tracks rolling performance metrics
- Detects anomalies
- Triggers alerts and auto-disabling
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys
from pathlib import Path
from typing import Optional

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


_drift_detector: Optional['DriftDetector'] = None


def get_drift_detector() -> 'DriftDetector':
    """Get global drift detector instance."""
    if _drift_detector is None:
        raise RuntimeError("Drift detector not initialized")
    return _drift_detector


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan handler."""
    global _drift_detector
    try:
        from app.detector.monitor import DriftDetector
        from app.db.database import init_database
        
        # Initialize database
        await init_database()
        
        # Initialize drift detector
        _drift_detector = DriftDetector()
        logger.info("Drift Detection Service started")
        
        yield
        
        logger.info("Drift Detection Service stopped")
        
    except Exception as e:
        logger.error(f"Lifespan error: {e}")
        raise


app = FastAPI(
    title="Drift Detection Service",
    description="Phase 9: Performance drift monitoring and auto-remediation",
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
        "service": "drift_detection_service",
        "version": "1.0.0"
    }


@app.get("/health/live")
async def health_live():
    """Liveness check."""
    return {"status": "alive", "service": "drift_detection_service"}


@app.get("/health/ready")
async def health_ready():
    """Readiness check."""
    try:
        detector = get_drift_detector()
        return {
            "status": "ready",
            "service": "drift_detection_service",
            "detector_ready": detector is not None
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
        port=8018,
    )
