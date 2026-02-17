import sys
import logging
from pathlib import Path
from fastapi import FastAPI
from .config import settings
from .logging import setup_logging
from .health import router as health_router

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.insert(0, notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logging.warning("Notification service not available")
    notification_client = None

logger = logging.getLogger(__name__)
setup_logging(settings.SERVICE_NAME)

app = FastAPI(
    title=settings.SERVICE_NAME,
    version=settings.VERSION
)

app.include_router(health_router)

@app.get("/")
def root():
    return {
        "service": settings.SERVICE_NAME,
        "env": settings.ENV,
        "version": settings.VERSION
    }

@app.get("/health")
def health():
    """Health check endpoint."""
    # Send webhook notification on health check
    if notification_client:
        try:
            notification_client.send_webhook_notification(
                user_id="health_service",
                event_type="health_check_passed",
                message=f"Health service health check passed"
            )
        except Exception as e:
            logger.warning(f"Failed to send health check notification: {e}")
    
    return {
        "status": "healthy",
        "service": settings.SERVICE_NAME,
        "version": settings.VERSION
    }

if __name__ == "__main__":
    import uvicorn
    # Port 8400 - Health Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8400)