"""
Migration: Create Ledger Tables

This migration creates the foundation for double-entry ledger accounting:
1. ledger_accounts - Represents balances for (user, asset, type) combinations
2. ledger_transactions - Groups multiple ledger entries that must balance
3. ledger_entries - Individual debit/credit entries

Execute with: python migrations/001_create_ledger.py
"""

from sqlalchemy import (
    create_engine, MetaData, Table, Column, String, Numeric, DateTime,
    ForeignKey, CheckConstraint, UniqueConstraint, Integer, Boolean,
    Index, event, TIMESTAMP, func
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from uuid import uuid4
import sys
import os

# Database connection string
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./wallet_service.db")


def create_ledger_tables():
    """Create ledger tables in database."""
    
    engine = create_engine(DATABASE_URL)
    metadata = MetaData()

    # LedgerAccount table
    ledger_accounts = Table(
        'ledger_accounts',
        metadata,
        Column('account_id', PG_UUID(as_uuid=True), primary_key=True, default=uuid4),
        Column('user_id', PG_UUID(as_uuid=True), nullable=True, index=True),
        Column('asset', String(20), nullable=False),
        Column('account_type', String(50), nullable=False),
        Column('status', String(20), default='ACTIVE'),
        Column('created_at', TIMESTAMP(timezone=True), server_default=func.now()),
        Column('updated_at', TIMESTAMP(timezone=True), onupdate=func.now()),
        
        # Constraints
        UniqueConstraint('user_id', 'asset', 'account_type', name='uq_account_identity'),
        Index('idx_account_asset_type', 'asset', 'account_type'),
        Index('idx_account_user_asset', 'user_id', 'asset'),
    )

    # LedgerTransaction table
    ledger_transactions = Table(
        'ledger_transactions',
        metadata,
        Column('transaction_id', PG_UUID(as_uuid=True), primary_key=True, default=uuid4),
        Column('reference_type', String(50), nullable=False),
        Column('external_reference', String(255), nullable=True, index=True),
        Column('idempotency_key', String(255), nullable=True, unique=True, index=True),
        Column('is_balanced', String(20), default='PENDING'),
        Column('asset', String(20), nullable=False),
        Column('description', String(500), nullable=True),
        Column('posted_at', TIMESTAMP(timezone=True), nullable=True),
        Column('created_at', TIMESTAMP(timezone=True), server_default=func.now()),
        Column('updated_at', TIMESTAMP(timezone=True), onupdate=func.now()),
        
        # Indexes
        Index('idx_transaction_reference', 'reference_type'),
        Index('idx_transaction_created', 'created_at'),
    )

    # LedgerEntry table
    ledger_entries = Table(
        'ledger_entries',
        metadata,
        Column('entry_id', PG_UUID(as_uuid=True), primary_key=True, default=uuid4),
        Column('transaction_id', PG_UUID(as_uuid=True), ForeignKey('ledger_transactions.transaction_id', ondelete='CASCADE'), nullable=False),
        Column('account_id', PG_UUID(as_uuid=True), ForeignKey('ledger_accounts.account_id', ondelete='CASCADE'), nullable=False),
        Column('debit_amount', Numeric(30, 10), default=0),
        Column('credit_amount', Numeric(30, 10), default=0),
        Column('balance_after', Numeric(30, 10), nullable=False),
        Column('created_at', TIMESTAMP(timezone=True), server_default=func.now()),
        
        # Constraints
        # Debit and credit are mutually exclusive
        CheckConstraint(
            "(debit_amount >= 0 AND credit_amount = 0) OR (debit_amount = 0 AND credit_amount > 0)",
            name='ck_debit_credit_exclusive'
        ),
        CheckConstraint('debit_amount >= 0', name='ck_debit_non_negative'),
        CheckConstraint('credit_amount >= 0', name='ck_credit_non_negative'),
        CheckConstraint('balance_after >= 0', name='ck_balance_non_negative'),
        
        # Indexes
        Index('idx_entry_account', 'account_id'),
        Index('idx_entry_transaction', 'transaction_id'),
        Index('idx_entry_created', 'created_at'),
    )

    # Create all tables
    print("Creating ledger tables...")
    try:
        metadata.create_all(engine)
        print("✓ Successfully created ledger tables")
        return True
    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        return False


if __name__ == "__main__":
    success = create_ledger_tables()
    sys.exit(0 if success else 1)

