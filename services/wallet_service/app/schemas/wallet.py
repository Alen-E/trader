"""Wallet Service Schemas."""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field


class WalletResponse(BaseModel):
    """Wallet response."""
    wallet_id: UUID
    user_id: UUID
    asset: str
    balance: float
    available_balance: float
    locked_balance: float
    status: str
    deposit_address: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class LedgerEntryResponse(BaseModel):
    """Ledger entry response."""
    ledger_entry_id: UUID
    wallet_id: UUID
    delta: float
    balance_after: float
    reason: str
    reference_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DepositRequest(BaseModel):
    """Deposit creation request."""
    user_id: UUID
    asset: str


class DepositResponse(BaseModel):
    """Deposit response."""
    deposit_id: UUID
    wallet_id: UUID
    deposit_address: str
    message: str = "Send funds to the address above"


class DepositHistoryResponse(BaseModel):
    """Deposit history response."""
    deposit_id: UUID
    tx_hash: str
    amount: float
    status: str
    confirmations: int
    required_confirmations: int
    created_at: datetime

    class Config:
        from_attributes = True


class WithdrawalRequest(BaseModel):
    """Withdrawal request."""
    wallet_id: UUID
    to_address: str
    amount: float
    user_id: UUID  # For auth


class WithdrawalResponse(BaseModel):
    """Withdrawal response."""
    withdrawal_id: UUID
    status: str
    amount: float
    fee: float
    to_address: str
    message: str = "Withdrawal request submitted"


class WithdrawalHistoryResponse(BaseModel):
    """Withdrawal history response."""
    withdrawal_id: UUID
    to_address: str
    amount: float
    fee: float
    status: str
    tx_hash: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class WalletHistoryResponse(BaseModel):
    """Complete wallet history."""
    wallet: WalletResponse
    ledger_entries: List[LedgerEntryResponse]
    deposits: List[DepositHistoryResponse]
    withdrawals: List[WithdrawalHistoryResponse]


class AddressWhitelistRequest(BaseModel):
    """Add address to whitelist."""
    address: str
    label: Optional[str] = None


class ReconciliationReport(BaseModel):
    """Daily reconciliation report."""
    date: datetime
    total_user_balance: float
    exchange_balance: float
    difference: float
    status: str  # "reconciled" or "mismatch"
    message: str
