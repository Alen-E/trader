"""Wallet Service Models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Enum as SQLEnum, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID

Base = declarative_base()


class WalletStatus(str, Enum):
    """Wallet status."""
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    CLOSED = "CLOSED"


class DepositStatus(str, Enum):
    """Deposit status."""
    PENDING = "PENDING"
    CONFIRMING = "CONFIRMING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"


class WithdrawalStatus(str, Enum):
    """Withdrawal status."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    PROCESSING = "PROCESSING"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Wallet(Base):
    """Wallet model."""
    __tablename__ = "wallets"

    wallet_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    asset = Column(String(10), nullable=False, index=True)  # BTC, USDT, ETH, etc.
    
    # Balances
    balance = Column(Float, default=0.0, nullable=False)  # Total balance
    available_balance = Column(Float, default=0.0, nullable=False)  # Can trade/withdraw
    locked_balance = Column(Float, default=0.0, nullable=False)  # In orders/withdrawals
    
    status = Column(SQLEnum(WalletStatus), default=WalletStatus.ACTIVE, nullable=False)
    
    # Deposit tracking
    deposit_address = Column(String(255), nullable=True, unique=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Wallet(wallet_id={self.wallet_id}, user_id={self.user_id}, asset={self.asset})>"


class LedgerEntry(Base):
    """Ledger entry for wallet transactions."""
    __tablename__ = "ledger_entries"

    ledger_entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    wallet_id = Column(UUID(as_uuid=True), ForeignKey("wallets.wallet_id"), nullable=False, index=True)
    event_id = Column(String(255), nullable=False, index=True)
    
    # Transaction details
    delta = Column(Float, nullable=False)  # Amount changed (positive or negative)
    balance_after = Column(Float, nullable=False)  # Balance after transaction
    reason = Column(String(255), nullable=False)  # deposit, withdrawal, trade, fee, etc.
    
    # Metadata
    reference_id = Column(String(255), nullable=True)  # tx_hash, order_id, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f"<LedgerEntry(ledger_entry_id={self.ledger_entry_id}, delta={self.delta})>"


class Deposit(Base):
    """Deposit tracking."""
    __tablename__ = "deposits"

    deposit_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    wallet_id = Column(UUID(as_uuid=True), ForeignKey("wallets.wallet_id"), nullable=False, index=True)
    event_id = Column(String(255), nullable=False, unique=True)
    
    # Blockchain details
    tx_hash = Column(String(255), nullable=False, unique=True, index=True)
    from_address = Column(String(255), nullable=False)
    to_address = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    
    # Confirmation tracking
    confirmations = Column(BigInteger, default=0, nullable=False)
    required_confirmations = Column(BigInteger, default=6, nullable=False)
    status = Column(SQLEnum(DepositStatus), default=DepositStatus.PENDING, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    confirmed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Deposit(deposit_id={self.deposit_id}, tx_hash={self.tx_hash})>"


class Withdrawal(Base):
    """Withdrawal tracking."""
    __tablename__ = "withdrawals"

    withdrawal_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    wallet_id = Column(UUID(as_uuid=True), ForeignKey("wallets.wallet_id"), nullable=False, index=True)
    event_id = Column(String(255), nullable=False, unique=True)
    
    # Withdrawal details
    to_address = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    fee = Column(Float, default=0.0, nullable=False)
    
    # Status tracking
    status = Column(SQLEnum(WithdrawalStatus), default=WithdrawalStatus.PENDING, nullable=False)
    
    # Blockchain
    tx_hash = Column(String(255), nullable=True)
    
    # Approval
    approved_by = Column(String(255), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    executed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Withdrawal(withdrawal_id={self.withdrawal_id}, to_address={self.to_address})>"


class AddressWhitelist(Base):
    """User's whitelisted withdrawal addresses."""
    __tablename__ = "address_whitelists"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    asset = Column(String(10), nullable=False)
    address = Column(String(255), nullable=False)
    label = Column(String(255), nullable=True)
    verified = Column(String, default=False, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AddressWhitelist(address={self.address}, asset={self.asset})>"
