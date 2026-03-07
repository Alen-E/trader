"""Fee Routes."""

import logging
import sys
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FeeConfiguration, HighWaterMark
from app.schemas import (
    FeeCalculationRequest,
    FeeCalculationResponse,
    FeeStatementResponse,
)

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.append(notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logger = logging.getLogger(__name__)
    logger.warning("Notification service not available")
    notification_client = None

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fees", tags=["fees"])


def get_or_create_hwm(db: Session, user_id: str) -> HighWaterMark:
    """Get or create high water mark for user."""
    hwm = db.query(HighWaterMark).filter(
        HighWaterMark.user_id == user_id
    ).first()
    
    if not hwm:
        hwm = HighWaterMark(user_id=user_id, hwm_value=0.0)
        db.add(hwm)
        db.commit()
    
    return hwm


def get_fee_config(db: Session) -> FeeConfiguration:
    """Get fee configuration."""
    config = db.query(FeeConfiguration).filter(
        FeeConfiguration.platform_id == "default"
    ).first()
    
    if not config:
        config = FeeConfiguration(
            platform_id="default",
            performance_fee_pct=20.0,
        )
        db.add(config)
        db.commit()
    
    return config


@router.post("/calculate", response_model=FeeCalculationResponse)
async def calculate_fees(
    request: FeeCalculationRequest,
    db: Session = Depends(get_db)
) -> FeeCalculationResponse:
    """Calculate fees for user."""
    logger.info(f"Calculating fees for user {request.user_id}")
    
    # Get configurations
    fee_config = get_fee_config(db)
    hwm = get_or_create_hwm(db, request.user_id)
    
    # Calculate fees only on realized profits
    fees_due = 0.0
    new_hwm = hwm.hwm_value
    
    if request.realized_pnl > hwm.hwm_value:
        profit_above_hwm = request.realized_pnl - hwm.hwm_value
        fees_due = profit_above_hwm * (fee_config.performance_fee_pct / 100.0)
        new_hwm = request.realized_pnl
        
        # Update high water mark
        hwm.hwm_value = new_hwm
        hwm.total_fees_accrued += fees_due
        db.commit()
    
    logger.info(f"Calculated fees: {fees_due} for user {request.user_id}")
    
    return FeeCalculationResponse(
        user_id=request.user_id,
        realized_pnl=request.realized_pnl,
        high_water_mark=hwm.hwm_value,
        fee_pct=fee_config.performance_fee_pct,
        fees_due=fees_due,
        new_hwm=new_hwm,
    )


@router.post("/collect/{user_id}")
async def collect_fees(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Collect fees from user."""
    logger.info(f"Collecting fees for user {user_id}")
    
    hwm = get_or_create_hwm(db, user_id)
    
    # In production, this would deduct from user wallet
    # and credit platform fee wallet
    
    hwm.total_fees_collected = hwm.total_fees_accrued
    db.commit()
    
    # Send notification
    if notification_client and hwm.total_fees_collected > 0:
        try:
            notification_client.send_fee_notification(
                user_id=user_id,
                email=f"user_{user_id}@platform.local",
                amount=hwm.total_fees_collected,
                currency="USD",
                reason="Performance fee deduction"
            )
        except Exception as e:
            logger.warning(f"Failed to send fee notification: {e}")
    
    return {
        "user_id": user_id,
        "fees_collected": hwm.total_fees_collected,
        "status": "collected"
    }


@router.get("/statement/{user_id}", response_model=FeeStatementResponse)
async def get_fee_statement(
    user_id: str,
    db: Session = Depends(get_db)
) -> FeeStatementResponse:
    """Get fee statement for user."""
    hwm = get_or_create_hwm(db, user_id)
    return FeeStatementResponse.from_orm(hwm)


@router.get("/config")
async def get_configuration(db: Session = Depends(get_db)):
    """Get fee configuration."""
    config = get_fee_config(db)
    return {
        "performance_fee_pct": config.performance_fee_pct,
        "calculation_period": config.calculation_period,
        "settlement_mode": config.settlement_mode,
    }
