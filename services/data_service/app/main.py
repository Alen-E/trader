from fastapi import FastAPI, HTTPException
from .loader import load_candles
import pandas as pd
import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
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

app = FastAPI(title="Data Service", version="1.0")


@app.get("/health")
def health():
    """Health check endpoint."""
    try:
        # Try to load candles to verify functionality
        df = load_candles()
        return {
            "status": "healthy",
            "service": "data_service",
            "version": "1.0",
            "records_available": len(df)
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "data_service",
            "version": "1.0",
            "error": str(e)
        }


@app.get("/health/live")
def health_live():
    """Liveness check - is service responding."""
    return {
        "status": "alive",
        "service": "data_service"
    }


@app.get("/health/ready")
def health_ready():
    """Readiness check - is service ready for traffic."""
    try:
        df = load_candles()
        return {
            "status": "ready",
            "service": "data_service",
            "checks": {
                "data_available": len(df) > 0
            }
        }
    except:
        return {
            "status": "not_ready",
            "service": "data_service",
            "checks": {
                "data_available": False
            }
        }


@app.get("/candles")
def get_candles():
    try:
        df = load_candles()

        # 🔐 JSON-safe conversion
        records = (
            df.astype(object)
              .where(pd.notnull(df), None)
              .to_dict(orient="records")
        )

        return records

    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))


# from fastapi import FastAPI
# from app.routes import router

# app = FastAPI(title="Data Service")

# app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    # Port 8000 - Data Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8000)