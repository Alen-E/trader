from fastapi import APIRouter, HTTPException
from app.loader import load_candles
from app.main import notification_client
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/candles")
def get_candles():
    try:
        candles = load_candles()
        
        # Send notification on successful data load
        if notification_client:
            try:
                notification_client.send_webhook_notification(
                    user_id="data_service",
                    event_type="data_load_success",
                    message=f"Data service successfully loaded {len(candles)} candles"
                )
            except Exception as e:
                logger.warning(f"Failed to send data load notification: {e}")
        
        return candles
    except Exception as e:
        # Send notification on data load failure
        if notification_client:
            try:
                notification_client.send_webhook_notification(
                    user_id="data_service",
                    event_type="data_load_failed",
                    message=f"Data service failed to load candles: {str(e)}"
                )
            except Exception as notif_err:
                logger.warning(f"Failed to send data load failure notification: {notif_err}")
        
        raise HTTPException(status_code=500, detail=str(e))
