"""Double-Entry Ledger Models for Phase 1."""

from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    Column, String, DateTime, ForeignKey, Enum as SQLEnum, 
    Numeric, Index, UniqueConstraint, CheckConstraint, Text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class AccountType(str, Enum):
    """Account types for ledger."""
    CASH = "CASH"              # User's actual balance
    TREASURY = "TREASURY"      # Company treasury
    ESCROW = "ESCROW"          # Funds in limbo (pending trades)
    DEFERRED = "DEFERRED"      # Deferred revenue/costs
    EXPENSE = "EXPENSE"        # Fee/cost accounts


class TransactionType(str, Enum):
    """Transaction types for ledger."""
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRADE = "TRADE"
    FEE = "FEE"
    REVERSAL = "REVERSAL"
    RECONCILIATION = "RECONCILIATION"


class LedgerAccount(Base):
    """
    Ledger account - represents a balance account.
    
    Key principle: Each combination of (user_id, asset, account_type) is unique.
    An account_id identifies a specific balance to be tracked.
    
    Example accounts:
    - Account 1: user_1, BTC, CASH        (user's BTC balance)
    - Account 2: company, BTC, TREASURY   (company's BTC treasury)
    - Account 3: user_1, BTC, ESCROW      (user's BTC in pending trade)
    """
    __tablename__ = "ledger_accounts"

    account_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Account identification
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)  # NULL for company accounts
    asset = Column(String(20), nullable=False, index=True)  # BTC, USDT, ETH, etc.
    account_type = Column(SQLEnum(AccountType), nullable=False)
    
    # Status
    status = Column(String(20), default='ACTIVE', nullable=False)  # ACTIVE, FROZEN, CLOSED
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'asset', 'account_type', name='uq_account_identity'),
        Index('idx_account_asset_type', 'asset', 'account_type'),
        Index('idx_account_user_asset', 'user_id', 'asset'),
    )

    def __repr__(self):
        return (f"<LedgerAccount(account_id={self.account_id}, "
                f"user_id={self.user_id}, asset={self.asset}, "
                f"type={self.account_type})>")


class LedgerTransaction(Base):
    """
    Transaction header - groups multiple ledger entries.
    
    Every financial transaction creates entries that must balance:
    SUM(debit) = SUM(credit)
    
    Example: Deposit of 1 BTC
    - Entry 1: Treasury DEBIT 1 BTC
    - Entry 2: User Cash CREDIT 1 BTC
    - Sum: 1 - 1 = 0 ✓
    """
    __tablename__ = "ledger_transactions"

    transaction_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Transaction identification
    reference_type = Column(SQLEnum(TransactionType), nullable=False, index=True)
    external_reference = Column(String(255), nullable=True, index=True)  # tx_hash, order_id, deposit_id
    idempotency_key = Column(String(255), nullable=True, unique=True, index=True)  # Prevent duplicates
    
    # Transaction details
    description = Column(Text, nullable=True)
    asset = Column(String(20), nullable=False)  # All entries in transaction use same asset
    
    # Validation state
    is_balanced = Column(String(20), default='PENDING', nullable=False)  # PENDING, VALID, INVALID
    validation_error = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    posted_at = Column(DateTime, nullable=True)  # When transaction was finalized
    
    # Constraints
    __table_args__ = (
        Index('idx_transaction_reference', 'reference_type', 'external_reference'),
        Index('idx_transaction_created', 'created_at'),
    )

    def __repr__(self):
        return (f"<LedgerTransaction(transaction_id={self.transaction_id}, "
                f"type={self.reference_type}, balance_status={self.is_balanced})>")


class LedgerEntry(Base):
    """
    Individual debit/credit entry.
    
    Key principle:
    - Each entry is either a DEBIT or a CREDIT, never both
    - DEBIT entries have debit_amount > 0, credit_amount = 0
    - CREDIT entries have debit_amount = 0, credit_amount > 0
    - balance_after tracks the account balance after this entry
    
    For deposit of 1 BTC to user:
    
    Entry 1 (Treasury):
      account_id: treasury_btc_account
      debit_amount: 1.0
      credit_amount: 0.0
      balance_after: -1.0  (treasury owes 1 BTC)
    
    Entry 2 (User):
      account_id: user_btc_account
      debit_amount: 0.0
      credit_amount: 1.0
      balance_after: 1.0  (user owns 1 BTC)
    """
    __tablename__ = "ledger_entries"

    entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Foreign keys
    transaction_id = Column(UUID(as_uuid=True), ForeignKey('ledger_transactions.transaction_id'), nullable=False, index=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey('ledger_accounts.account_id'), nullable=False, index=True)
    
    # Amounts (NUMERIC(30,10) = 30 digits total, 10 decimal places)
    # This allows up to 99999999999999999999 with 10 decimal precision
    debit_amount = Column(Numeric(30, 10), nullable=False, default=0)
    credit_amount = Column(Numeric(30, 10), nullable=False, default=0)
    
    # Balance tracking
    balance_after = Column(Numeric(30, 10), nullable=False)  # Account balance after this entry
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Constraints
    __table_args__ = (
        # Ensure only debit or credit, not both
        CheckConstraint('(debit_amount > 0 AND credit_amount = 0) OR (debit_amount = 0 AND credit_amount > 0)', 
                       name='ck_entry_debit_credit_exclusive'),
        # Ensure amounts are non-negative
        CheckConstraint('debit_amount >= 0 AND credit_amount >= 0', 
                       name='ck_entry_amounts_nonnegative'),
        Index('idx_entry_account', 'account_id'),
        Index('idx_entry_transaction', 'transaction_id'),
        Index('idx_entry_created', 'created_at'),
    )

    def __repr__(self):
        if self.debit_amount > 0:
            return (f"<LedgerEntry(entry_id={self.entry_id}, "
                   f"DEBIT: {self.debit_amount})>")
        else:
            return (f"<LedgerEntry(entry_id={self.entry_id}, "
                   f"CREDIT: {self.credit_amount})>")


# Keep existing wallet model for backward compatibility but enhance it
class Wallet(Base):
    """Enhanced Wallet model with ledger account integration."""
    __tablename__ = "wallets"

    wallet_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    asset = Column(String(10), nullable=False, index=True)  # BTC, USDT, ETH, etc.
    
    # Status
    status = Column(String(20), default='ACTIVE', nullable=False)
    
    # Deposit tracking
    deposit_address = Column(String(255), nullable=True, unique=True)
    
    # Ledger integration
    cash_account_id = Column(UUID(as_uuid=True), ForeignKey('ledger_accounts.account_id'), nullable=True)
    escrow_account_id = Column(UUID(as_uuid=True), ForeignKey('ledger_accounts.account_id'), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        UniqueConstraint('user_id', 'asset', name='uq_wallet_user_asset'),
        Index('idx_wallet_user', 'user_id'),
        Index('idx_wallet_asset', 'asset'),
    )

    def __repr__(self):
        return (f"<Wallet(wallet_id={self.wallet_id}, "
               f"user_id={self.user_id}, asset={self.asset})>")

