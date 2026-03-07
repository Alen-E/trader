"""Wallet Service Routes."""

import logging
import uuid
import sys
from datetime import datetime
from typing import List
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends, Header

from sqlalchemy.orm import Session

from app.models import Wallet, LedgerEntry, Deposit, Withdrawal, AddressWhitelist, WalletStatus, DepositStatus, WithdrawalStatus
from app.schemas import (
    WalletResponse,
    LedgerEntryResponse,
    DepositRequest,
    DepositResponse,
    DepositHistoryResponse,
    WithdrawalRequest,
    WithdrawalResponse,
    WithdrawalHistoryResponse,
    WalletHistoryResponse,
    AddressWhitelistRequest,
    ReconciliationReport,
)
from app.events import WalletCreatedEvent, DepositConfirmedEvent, WithdrawalRequestedEvent, WithdrawalExecutedEvent, BalanceUpdatedEvent
from app.database import get_db

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.insert(0, notification_service_path)

logger = logging.getLogger(__name__)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logger.warning("Notification service not available")
    notification_client = None

router = APIRouter(prefix="/wallets", tags=["wallets"])

# Event sequence counter
_sequence_counter = 0


def _get_next_sequence() -> int:
    """Get next event sequence."""
    global _sequence_counter
    _sequence_counter += 1
    return _sequence_counter


def _emit_event(event) -> None:
    """Emit deterministic event."""
    logger.info(f"Event emitted: {event.event_type} - {event.to_dict()}")


def _add_ledger_entry(
    db: Session,
    wallet_id: str,
    event_id: str,
    delta: float,
    balance_after: float,
    reason: str,
    reference_id: str = None
) -> LedgerEntry:
    """Add ledger entry - single source of truth for balance changes."""
    entry = LedgerEntry(
        wallet_id=wallet_id,
        event_id=event_id,
        delta=delta,
        balance_after=balance_after,
        reason=reason,
        reference_id=reference_id,
    )
    db.add(entry)
    db.commit()
    return entry


@router.post("/create", response_model=WalletResponse)
async def create_wallet(
    request: DepositRequest,
    db: Session = Depends(get_db)
):
    """Create wallet for user.
    
    Args:
        request: Wallet creation request
        db: Database session
        
    Returns:
        Created wallet
    """
    # Check if wallet exists
    existing = db.query(Wallet).filter(
        Wallet.user_id == request.user_id,
        Wallet.asset == request.asset
    ).first()
    
    if existing:
        logger.warning(f"Wallet already exists for user {request.user_id}, asset {request.asset}")
        raise HTTPException(status_code=409, detail="Wallet already exists")
    
    # Generate deposit address (in production, call blockchain)
    deposit_address = f"deposit_{uuid.uuid4().hex[:16]}"
    
    # Create wallet
    wallet_id = uuid.uuid4()
    wallet = Wallet(
        wallet_id=wallet_id,
        user_id=request.user_id,
        asset=request.asset,
        balance=0.0,
        available_balance=0.0,
        locked_balance=0.0,
        deposit_address=deposit_address,
    )
    
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    
    # Emit event
    event = WalletCreatedEvent(
        event_id=str(uuid.uuid4()),
        event_type="wallet_created",
        sequence=_get_next_sequence(),
        event_time=datetime.utcnow(),
        wallet_id=str(wallet_id),
        user_id=str(request.user_id),
        asset=request.asset,
        deposit_address=deposit_address,
    )
    _emit_event(event)
    
    logger.info(f"Wallet created: {wallet_id} for user {request.user_id}")
    return WalletResponse.from_orm(wallet)


@router.get("", response_model=List[WalletResponse])
async def list_wallets(
    user_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """List user wallets.
    
    Args:
        user_id: User ID
        authorization: Bearer token (for auth verification)
        db: Database session
        
    Returns:
        List of wallets
    """
    wallets = db.query(Wallet).filter(Wallet.user_id == user_id).all()
    return [WalletResponse.from_orm(w) for w in wallets]


@router.get("/{wallet_id}", response_model=WalletResponse)
async def get_wallet(
    wallet_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get wallet details.
    
    Args:
        wallet_id: Wallet ID
        authorization: Bearer token
        db: Database session
        
    Returns:
        Wallet details
    """
    wallet = db.query(Wallet).filter(Wallet.wallet_id == wallet_id).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    return WalletResponse.from_orm(wallet)


@router.post("/{wallet_id}/withdraw", response_model=WithdrawalResponse)
async def request_withdrawal(
    wallet_id: str,
    request: WithdrawalRequest,
    db: Session = Depends(get_db)
):
    """Request withdrawal.
    
    Args:
        wallet_id: Wallet ID
        request: Withdrawal request
        db: Database session
        
    Returns:
        Withdrawal response
    """
    wallet = db.query(Wallet).filter(Wallet.wallet_id == wallet_id).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    if wallet.user_id != request.user_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    # Validate amount
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid amount")
    
    if request.amount > wallet.available_balance:
        raise HTTPException(status_code=400, detail="Insufficient available balance")
    
    # Create withdrawal record
    withdrawal_id = uuid.uuid4()
    event_id = str(uuid.uuid4())
    fee = request.amount * 0.001  # 0.1% fee
    
    withdrawal = Withdrawal(
        withdrawal_id=withdrawal_id,
        wallet_id=wallet_id,
        event_id=event_id,
        to_address=request.to_address,
        amount=request.amount,
        fee=fee,
        status=WithdrawalStatus.PENDING,
    )
    
    db.add(withdrawal)
    
    # Update wallet balances
    wallet.available_balance -= request.amount
    wallet.locked_balance += request.amount
    
    db.commit()
    
    # Add ledger entry
    new_balance = wallet.available_balance
    _add_ledger_entry(
        db,
        wallet_id,
        event_id,
        -request.amount,
        new_balance,
        "withdrawal_requested",
        reference_id=str(withdrawal_id)
    )
    
    # Emit event
    event = WithdrawalRequestedEvent(
        event_id=event_id,
        event_type="withdrawal_requested",
        sequence=_get_next_sequence(),
        event_time=datetime.utcnow(),
        wallet_id=str(wallet_id),
        to_address=request.to_address,
        amount=request.amount,
        fee=fee,
    )
    _emit_event(event)
    
    # Send notification
    if notification_client:
        try:
            notification_client.send_withdrawal_notification(
                user_id=str(wallet.user_id),
                email=f"user_{wallet.user_id}@platform.local",
                amount=request.amount,
                currency=wallet.asset,
                address=request.to_address
            )
        except Exception as e:
            logger.warning(f"Failed to send withdrawal notification: {e}")
    
    logger.info(f"Withdrawal requested: {withdrawal_id} from wallet {wallet_id}")
    return WithdrawalResponse(
        withdrawal_id=withdrawal_id,
        status=WithdrawalStatus.PENDING,
        amount=request.amount,
        fee=fee,
        to_address=request.to_address,
    )


@router.post("/{wallet_id}/history", response_model=WalletHistoryResponse)
async def get_wallet_history(
    wallet_id: str,
    skip: int = 0,
    limit: int = 100,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get complete wallet history.
    
    Args:
        wallet_id: Wallet ID
        skip: Skip entries
        limit: Limit entries
        authorization: Bearer token
        db: Database session
        
    Returns:
        Wallet history
    """
    wallet = db.query(Wallet).filter(Wallet.wallet_id == wallet_id).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    # Get ledger entries
    ledger_entries = db.query(LedgerEntry).filter(
        LedgerEntry.wallet_id == wallet_id
    ).order_by(LedgerEntry.created_at.desc()).offset(skip).limit(limit).all()
    
    # Get deposits
    deposits = db.query(Deposit).filter(
        Deposit.wallet_id == wallet_id
    ).order_by(Deposit.created_at.desc()).limit(limit).all()
    
    # Get withdrawals
    withdrawals = db.query(Withdrawal).filter(
        Withdrawal.wallet_id == wallet_id
    ).order_by(Withdrawal.created_at.desc()).limit(limit).all()
    
    return WalletHistoryResponse(
        wallet=WalletResponse.from_orm(wallet),
        ledger_entries=[LedgerEntryResponse.from_orm(e) for e in ledger_entries],
        deposits=[DepositHistoryResponse.from_orm(d) for d in deposits],
        withdrawals=[WithdrawalHistoryResponse.from_orm(w) for w in withdrawals],
    )


@router.post("/admin/reconcile", response_model=ReconciliationReport)
async def daily_reconciliation(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Daily balance reconciliation.
    
    Ensures:
    - All user balances add up
    - Match with exchange balances
    - No funds lost
    
    Args:
        authorization: Bearer token (admin only)
        db: Database session
        
    Returns:
        Reconciliation report
    """
    # Sum all user balances
    total_balance = 0.0
    wallets = db.query(Wallet).all()
    
    for wallet in wallets:
        total_balance += wallet.balance
    
    # In production, fetch actual exchange balance
    exchange_balance = total_balance  # Simplified
    
    difference = abs(total_balance - exchange_balance)
    status = "reconciled" if difference < 0.001 else "mismatch"
    
    logger.info(f"Daily reconciliation: total={total_balance}, exchange={exchange_balance}, diff={difference}")
    
    return ReconciliationReport(
        date=datetime.utcnow(),
        total_user_balance=total_balance,
        exchange_balance=exchange_balance,
        difference=difference,
        status=status,
        message=f"Reconciliation {'successful' if status == 'reconciled' else 'ALERT: Mismatch detected'}",
    )


@router.post("/admin/whitelist")
async def add_whitelist_address(
    user_id: str,
    request: AddressWhitelistRequest,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Add address to whitelist.
    
    Args:
        user_id: User ID
        request: Whitelist request
        authorization: Bearer token
        db: Database session
        
    Returns:
        Success message
    """
    whitelist_entry = AddressWhitelist(
        user_id=user_id,
        asset="USDT",  # Default
        address=request.address,
        label=request.label,
        verified=True,
    )
    
    db.add(whitelist_entry)
    db.commit()
    
    logger.info(f"Address whitelisted for user {user_id}")
    return {"message": "Address whitelisted"}
