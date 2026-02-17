"""Wallet Service Events."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID


class WalletEventType(str, Enum):
    """Wallet event types."""
    WALLET_CREATED = "wallet_created"
    DEPOSIT_DETECTED = "deposit_detected"
    DEPOSIT_CONFIRMED = "deposit_confirmed"
    WITHDRAWAL_REQUESTED = "withdrawal_requested"
    WITHDRAWAL_APPROVED = "withdrawal_approved"
    WITHDRAWAL_EXECUTED = "withdrawal_executed"
    BALANCE_UPDATED = "balance_updated"


@dataclass
class DeterministicEvent:
    """Base event for deterministic execution."""
    event_id: str
    event_type: str
    sequence: int
    event_time: datetime
    source_service: str = "wallet_service"
    payload: dict = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "sequence": self.sequence,
            "event_time": self.event_time.isoformat(),
            "source_service": self.source_service,
            "payload": self.payload or {},
        }


@dataclass
class WalletCreatedEvent(DeterministicEvent):
    """Wallet created event."""
    wallet_id: str = None
    user_id: str = None
    asset: str = None
    deposit_address: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "wallet_id": self.wallet_id,
            "user_id": self.user_id,
            "asset": self.asset,
            "deposit_address": self.deposit_address,
        })


@dataclass
class DepositConfirmedEvent(DeterministicEvent):
    """Deposit confirmed event."""
    wallet_id: str = None
    tx_hash: str = None
    amount: float = None
    confirmations: int = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "wallet_id": self.wallet_id,
            "tx_hash": self.tx_hash,
            "amount": self.amount,
            "confirmations": self.confirmations,
        })


@dataclass
class WithdrawalRequestedEvent(DeterministicEvent):
    """Withdrawal requested event."""
    wallet_id: str = None
    to_address: str = None
    amount: float = None
    fee: float = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "wallet_id": self.wallet_id,
            "to_address": self.to_address,
            "amount": self.amount,
            "fee": self.fee,
        })


@dataclass
class WithdrawalExecutedEvent(DeterministicEvent):
    """Withdrawal executed event."""
    wallet_id: str = None
    tx_hash: str = None
    amount: float = None
    fee: float = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "wallet_id": self.wallet_id,
            "tx_hash": self.tx_hash,
            "amount": self.amount,
            "fee": self.fee,
        })


@dataclass
class BalanceUpdatedEvent(DeterministicEvent):
    """Balance updated event."""
    wallet_id: str = None
    available_balance: float = None
    locked_balance: float = None
    reason: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "wallet_id": self.wallet_id,
            "available_balance": self.available_balance,
            "locked_balance": self.locked_balance,
            "reason": self.reason,
        })
