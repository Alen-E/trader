from fastapi import FastAPI
import sys
from pathlib import Path
import logging

from .models import TradeRequest
from .risk import approve_trade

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

app = FastAPI(title="Risk Service", version="1.0")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "risk_service",
        "version": "1.0"
    }


@app.get("/health/live")
def health_live():
    """Liveness check - is service responding."""
    return {
        "status": "alive",
        "service": "risk_service"
    }


@app.get("/health/ready")
def health_ready():
    """Readiness check - is service ready for traffic."""
    return {
        "status": "ready",
        "service": "risk_service",
        "checks": {
            "risk_engine": True
        }
    }


@app.post("/risk/approve")
def approve(trade: TradeRequest):
    approved, reason = approve_trade(trade)
    
    # Send security alert if trade rejected
    if not approved and notification_client:
        try:
            notification_client.send_security_alert(
                user_id="system",
                email="admin@platform.local",
                alert_type="risk_alert",
                description=f"Trade rejected for {trade.symbol}: {reason}"
            )
        except Exception as e:
            logger.warning(f"Failed to send risk alert notification: {e}")
    
    return {
        "approved": approved,
        "reason": reason
    }

if __name__ == "__main__":
    import uvicorn
    # Port 8011 - Risk Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8011)