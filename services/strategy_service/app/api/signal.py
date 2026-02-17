"""REST API endpoints for signal generation."""
from fastapi import APIRouter, HTTPException, Depends, status
from typing import Optional
import sys
from pathlib import Path

from app.models.inputs import FeatureData
from app.models.outputs import TradeIntent, SignalType
from app.services.signal_service import SignalService
from app.utils.logging import get_logger

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.insert(0, notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logger_init = get_logger(__name__)
    logger_init.warning("Notification service not available")
    notification_client = None

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["signals"])

# Dependency: Signal service instance
_signal_service_instance: Optional[SignalService] = None


def set_signal_service(service: SignalService) -> None:
    """Set the signal service instance.
    
    Args:
        service: SignalService instance to use
    """
    global _signal_service_instance
    _signal_service_instance = service


def get_signal_service() -> SignalService:
    """Dependency to get signal service.
    
    Returns:
        SignalService instance
        
    Raises:
        RuntimeError: If service not initialized
    """
    if _signal_service_instance is None:
        raise RuntimeError("Signal service not initialized")
    return _signal_service_instance


@router.post(
    "/signal/generate",
    response_model=TradeIntent,
    status_code=status.HTTP_200_OK,
    summary="Generate trading signal",
    description="Generate a trade intent from technical feature data"
)
async def generate_signal(
    feature_data: FeatureData,
    signal_service: SignalService = Depends(get_signal_service)
) -> TradeIntent:
    """Generate a trade signal from feature data.
    
    This is the main endpoint that Phase 2 (Feature Service) calls to request
    a trading signal. The response is sent to Phase 4 (Risk Management Service).
    
    Args:
        feature_data: Technical indicators and metadata from Phase 2
        signal_service: Injected signal service
        
    Returns:
        TradeIntent with signal type, confidence, and parameters
        
    Raises:
        HTTPException: On signal generation failure
    """
    try:
        logger.info(
            "signal_generation_request",
            symbol=feature_data.symbol,
            timestamp=feature_data.timestamp,
            exchange=feature_data.exchange
        )
        
        intent = await signal_service.generate_trade_intent(feature_data)
        
        logger.info(
            "signal_generation_success",
            intent_id=str(intent.intent_id),
            signal_type=intent.signal_type.value,
            confidence=intent.confidence,
            symbol=feature_data.symbol,
            processing_time_ms=intent.processing_time_ms
        )
        
        # Send trade notification
        if notification_client and intent.signal_type != SignalType.NEUTRAL:
            try:
                notification_client.send_trade_notification(
                    user_id="system_trader",
                    email="trader@platform.local",
                    symbol=feature_data.symbol,
                    side="BUY" if intent.signal_type == SignalType.LONG else "SELL",
                    quantity=intent.size if hasattr(intent, 'size') else 1.0,
                    price=feature_data.last_price if hasattr(feature_data, 'last_price') else 0.0
                )
            except Exception as e:
                logger.warning(f"Failed to send trade notification: {e}")
        
        return intent
        
    except ValueError as e:
        logger.error(
            "signal_generation_validation_error",
            error=str(e),
            symbol=feature_data.symbol,
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Validation error: {str(e)}"
        )
    except Exception as e:
        logger.error(
            "signal_generation_failed",
            error=str(e),
            symbol=feature_data.symbol,
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Signal generation failed"
        )


@router.get(
    "/signal/status",
    summary="Signal service health check",
    description="Check if signal generation service is operational"
)
async def signal_status(
    signal_service: SignalService = Depends(get_signal_service)
) -> dict:
    """Health check for signal generation service.
    
    Args:
        signal_service: Injected signal service
        
    Returns:
        Status dictionary
    """
    try:
        logger.debug("signal_status_check")
        return {
            "status": "healthy",
            "service": "strategy-signal",
            "version": signal_service.config.strategy_version
        }
    except Exception as e:
        logger.error("signal_status_check_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Signal service unhealthy"
        )