"""Trading Accounts Routes."""

import logging
import sys
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import TradingAccount, AllocationStatus
from app.schemas import (
    TradingAccountResponse,
    AllocateFundsRequest,
    ReleaseFundsRequest,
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
router = APIRouter(prefix="/accounts", tags=["trading_accounts"])


@router.post("/allocate", response_model=TradingAccountResponse)
async def allocate_funds(
    request: AllocateFundsRequest,
    db: Session = Depends(get_db)
):
    """Allocate funds to trading account."""
    logger.info(f"Allocating {request.amount} for user {request.user_id}")
    
    # Get or create trading account
    account = db.query(TradingAccount).filter(
        TradingAccount.user_id == request.user_id
    ).first()
    
    if not account:
        account = TradingAccount(
            user_id=request.user_id,
            wallet_balance=0.0,
            trading_balance=0.0,
            allocated_amount=0.0,
        )
        db.add(account)
    
    # Allocate funds
    account.allocated_amount += request.amount
    account.trading_balance += request.amount
    account.status = AllocationStatus.ALLOCATED
    if request.max_loss:
        account.max_trading_loss = request.max_loss
    
    db.commit()
    db.refresh(account)
    
    # Send notification
    if notification_client:
        try:
            notification_client.send_deposit_notification(
                user_id=str(request.user_id),
                email=f"user_{request.user_id}@platform.local",
                amount=request.amount,
                currency="USD"
            )
        except Exception as e:
            logger.warning(f"Failed to send deposit notification: {e}")
    
    logger.info(f"Allocated {request.amount} for user {request.user_id}")
    return TradingAccountResponse.from_orm(account)


@router.post("/release", response_model=TradingAccountResponse)
async def release_funds(
    request: ReleaseFundsRequest,
    db: Session = Depends(get_db)
):
    """Release funds from trading account."""
    logger.info(f"Releasing {request.amount} for user {request.user_id}")
    
    account = db.query(TradingAccount).filter(
        TradingAccount.user_id == request.user_id
    ).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    if account.trading_balance < request.amount:
        raise HTTPException(
            status_code=400,
            detail="Insufficient trading balance"
        )
    
    # Release funds
    account.trading_balance -= request.amount
    account.allocated_amount -= request.amount
    account.status = AllocationStatus.RELEASED
    
    db.commit()
    db.refresh(account)
    
    logger.info(f"Released {request.amount} for user {request.user_id}")
    return TradingAccountResponse.from_orm(account)


@router.get("/{user_id}", response_model=TradingAccountResponse)
async def get_account(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get trading account for user."""
    account = db.query(TradingAccount).filter(
        TradingAccount.user_id == user_id
    ).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    return TradingAccountResponse.from_orm(account)


@router.get("/", response_model=list)
async def list_accounts(db: Session = Depends(get_db)):
    """List all trading accounts."""
    accounts = db.query(TradingAccount).all()
    return [TradingAccountResponse.from_orm(a) for a in accounts]
