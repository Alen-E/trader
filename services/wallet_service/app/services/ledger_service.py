"""
Ledger Service - Double-Entry Ledger Operations

Implements financial invariant:
SUM(debit) - SUM(credit) = 0 for every transaction

This service ensures all ledger transactions are atomic, balanced, and maintain
the critical invariant that debits always equal credits.
"""

from decimal import Decimal
from typing import List, Dict, Optional, Tuple
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_
from sqlalchemy.exc import IntegrityError

from app.models.ledger import (
    LedgerAccount, LedgerTransaction, LedgerEntry,
    AccountType, TransactionType
)


class LedgerException(Exception):
    """Base ledger exceptions."""
    pass


class InvariantViolationException(LedgerException):
    """Raised when ledger invariant (debits = credits) is violated."""
    pass


class NegativeBalanceException(LedgerException):
    """Raised when operation would create negative balance."""
    pass


class IdempotencyException(LedgerException):
    """Raised when idempotency key conflicts."""
    pass


class LedgerService:
    """
    Service for managing double-entry ledger transactions.
    
    All operations are atomic and validate the critical invariant:
    For every transaction: SUM(debit_amount) = SUM(credit_amount)
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def create_account(
        self,
        user_id: Optional[UUID],
        asset: str,
        account_type: AccountType,
        status: str = "ACTIVE"
    ) -> LedgerAccount:
        """
        Create a new ledger account.
        
        An account represents a balance for a specific (user, asset, type) combination.
        
        Args:
            user_id: User who owns this account (None for company accounts)
            asset: Asset type (BTC, USDT, ETH)
            account_type: Type of account (CASH, TREASURY, ESCROW, etc.)
            status: Initial status (default ACTIVE)
            
        Returns:
            Created LedgerAccount
            
        Raises:
            IntegrityError: If account already exists
        """
        try:
            account = LedgerAccount(
                user_id=user_id,
                asset=asset,
                account_type=account_type,
                status=status
            )
            self.db.add(account)
            self.db.commit()
            return account
        except IntegrityError as e:
            self.db.rollback()
            raise LedgerException(f"Account already exists: {str(e)}")

    def get_account(
        self,
        user_id: Optional[UUID],
        asset: str,
        account_type: AccountType
    ) -> Optional[LedgerAccount]:
        """
        Get existing account or None.
        
        Args:
            user_id: User ID (None for company accounts)
            asset: Asset type
            account_type: Account type
            
        Returns:
            LedgerAccount if found, None otherwise
        """
        return self.db.query(LedgerAccount).filter(
            and_(
                LedgerAccount.user_id == user_id,
                LedgerAccount.asset == asset,
                LedgerAccount.account_type == account_type
            )
        ).first()

    def get_or_create_account(
        self,
        user_id: Optional[UUID],
        asset: str,
        account_type: AccountType
    ) -> LedgerAccount:
        """
        Get existing account or create if not exists.
        
        Args:
            user_id: User ID
            asset: Asset type
            account_type: Account type
            
        Returns:
            LedgerAccount (existing or newly created)
        """
        account = self.get_account(user_id, asset, account_type)
        if account is None:
            account = self.create_account(user_id, asset, account_type)
        return account

    def get_account_balance(self, account_id: UUID) -> Decimal:
        """
        Get current balance for an account.
        
        Balance = sum of all (debit - credit) entries for the account.
        
        Args:
            account_id: Account ID
            
        Returns:
            Current balance as Decimal
        """
        # Get most recent balance_after for this account
        latest_entry = self.db.query(LedgerEntry).filter(
            LedgerEntry.account_id == account_id
        ).order_by(LedgerEntry.created_at.desc()).first()

        if latest_entry:
            return latest_entry.balance_after
        else:
            # No entries means zero balance
            return Decimal('0')

    def create_transaction(
        self,
        entries: List[Dict],
        reference_type: TransactionType,
        external_reference: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        description: Optional[str] = None,
        asset: Optional[str] = None
    ) -> LedgerTransaction:
        """
        Create a balanced ledger transaction.
        
        This is the main operation to post financial transactions.
        
        Critical: All entries must balance (sum(debits) = sum(credits))
        
        Args:
            entries: List of dicts:
                [{
                    'account_id': UUID,
                    'debit_amount': Decimal or None,
                    'credit_amount': Decimal or None,
                }]
            reference_type: Type of transaction (DEPOSIT, WITHDRAWAL, etc.)
            external_reference: Reference ID (tx_hash, order_id, etc.)
            idempotency_key: Unique key to prevent duplicate posting
            description: Human-readable description
            asset: Asset type (must be consistent with all accounts)
            
        Returns:
            LedgerTransaction (posted and validated)
            
        Raises:
            InvariantViolationException: If entries don't balance
            NegativeBalanceException: If would create negative balance
            IdempotencyException: If idempotency_key already posted
        """

        # Check idempotency
        if idempotency_key:
            existing = self.db.query(LedgerTransaction).filter(
                LedgerTransaction.idempotency_key == idempotency_key
            ).first()
            if existing:
                raise IdempotencyException(f"Transaction already posted: {existing.transaction_id}")

        # Create transaction header
        transaction = LedgerTransaction(
            reference_type=reference_type,
            external_reference=external_reference,
            idempotency_key=idempotency_key,
            description=description,
            asset=asset or "UNKNOWN"
        )
        self.db.add(transaction)
        self.db.flush()  # Get transaction_id without committing

        try:
            # Build entries with balance tracking
            total_debits = Decimal('0')
            total_credits = Decimal('0')
            
            ledger_entries = []
            
            for entry_data in entries:
                account_id = entry_data['account_id']
                debit_amount = Decimal(str(entry_data.get('debit_amount') or 0))
                credit_amount = Decimal(str(entry_data.get('credit_amount') or 0))
                
                # Validation
                if debit_amount < 0 or credit_amount < 0:
                    raise ValueError("Amounts must be non-negative")
                if debit_amount > 0 and credit_amount > 0:
                    raise ValueError("Entry cannot have both debit and credit")
                if debit_amount == 0 and credit_amount == 0:
                    raise ValueError("Entry must have either debit or credit")
                
                # Get current account balance
                current_balance = self.get_account_balance(account_id)
                
                # Calculate balance after this entry
                balance_after = current_balance + debit_amount - credit_amount
                
                # Check for negative balance
                if balance_after < 0:
                    raise NegativeBalanceException(
                        f"Account {account_id} would have negative balance: {balance_after}"
                    )
                
                # Create entry
                entry = LedgerEntry(
                    transaction_id=transaction.transaction_id,
                    account_id=account_id,
                    debit_amount=debit_amount,
                    credit_amount=credit_amount,
                    balance_after=balance_after
                )
                ledger_entries.append(entry)
                self.db.add(entry)
                
                # Accumulate totals
                total_debits += debit_amount
                total_credits += credit_amount
            
            # Validate invariant: debits = credits
            if total_debits != total_credits:
                raise InvariantViolationException(
                    f"Transaction not balanced: debits={total_debits}, credits={total_credits}"
                )
            
            # Mark transaction as valid
            transaction.is_balanced = "VALID"
            transaction.posted_at = func.now()
            
            # Commit everything atomically
            self.db.commit()
            
            return transaction
            
        except Exception as e:
            self.db.rollback()
            if isinstance(e, LedgerException):
                raise
            raise LedgerException(f"Transaction failed: {str(e)}")

    def validate_balance(self, transaction_id: UUID) -> Tuple[bool, str]:
        """
        Validate that a transaction is balanced.
        
        Args:
            transaction_id: Transaction to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Get all entries for transaction
        entries = self.db.query(LedgerEntry).filter(
            LedgerEntry.transaction_id == transaction_id
        ).all()
        
        if not entries:
            return False, "Transaction has no entries"
        
        total_debits = sum(Decimal(str(e.debit_amount)) for e in entries)
        total_credits = sum(Decimal(str(e.credit_amount)) for e in entries)
        
        if total_debits != total_credits:
            return False, f"Imbalanced: debits={total_debits}, credits={total_credits}"
        
        return True, ""

    def validate_account_balance(self, account_id: UUID) -> Tuple[bool, str]:
        """
        Validate that an account's balance_after values are correct.
        
        Re-calculates balance from entries and compares to stored balance_after.
        
        Args:
            account_id: Account to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        entries = self.db.query(LedgerEntry).filter(
            LedgerEntry.account_id == account_id
        ).order_by(LedgerEntry.created_at).all()
        
        if not entries:
            return True, ""  # No entries = valid
        
        running_balance = Decimal('0')
        
        for entry in entries:
            running_balance += Decimal(str(entry.debit_amount))
            running_balance -= Decimal(str(entry.credit_amount))
            
            if running_balance != Decimal(str(entry.balance_after)):
                return False, (f"Entry {entry.entry_id} has incorrect balance_after. "
                              f"Expected: {running_balance}, Got: {entry.balance_after}")
        
        return True, ""

    def validate_all_invariants(self) -> Dict[str, any]:
        """
        Validate all ledger invariants across entire system.
        
        Returns:
            Dict with validation results:
            {
                'all_valid': bool,
                'invalid_transactions': [],
                'invalid_accounts': [],
                'errors': []
            }
        """
        results = {
            'all_valid': True,
            'invalid_transactions': [],
            'invalid_accounts': [],
            'errors': []
        }
        
        # Check all transactions are balanced
        transactions = self.db.query(LedgerTransaction).all()
        for txn in transactions:
            is_valid, error = self.validate_balance(txn.transaction_id)
            if not is_valid:
                results['invalid_transactions'].append({
                    'transaction_id': str(txn.transaction_id),
                    'error': error
                })
                results['all_valid'] = False
        
        # Check all accounts have correct balances
        accounts = self.db.query(LedgerAccount).all()
        for account in accounts:
            is_valid, error = self.validate_account_balance(account.account_id)
            if not is_valid:
                results['invalid_accounts'].append({
                    'account_id': str(account.account_id),
                    'error': error
                })
                results['all_valid'] = False
        
        return results

    def get_account_history(
        self,
        account_id: UUID,
        limit: int = 100
    ) -> List[LedgerEntry]:
        """
        Get recent transaction history for an account.
        
        Args:
            account_id: Account ID
            limit: Maximum number of entries to return
            
        Returns:
            List of LedgerEntry objects (most recent first)
        """
        return self.db.query(LedgerEntry).filter(
            LedgerEntry.account_id == account_id
        ).order_by(LedgerEntry.created_at.desc()).limit(limit).all()

    def get_transaction_entries(self, transaction_id: UUID) -> List[LedgerEntry]:
        """
        Get all entries in a transaction.
        
        Args:
            transaction_id: Transaction ID
            
        Returns:
            List of all entries in the transaction
        """
        return self.db.query(LedgerEntry).filter(
            LedgerEntry.transaction_id == transaction_id
        ).order_by(LedgerEntry.created_at).all()

