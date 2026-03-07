"""
Wallet Service - Custodial Wallet Operations

Manages user wallets with proper ledger accounting.
Each wallet links to underlying ledger accounts:
- CASH account: User's spendable balance
- ESCROW account: Funds held during withdrawal/trading
- TREASURY account: Company's custodial holdings
"""

from decimal import Decimal
from typing import Dict, Optional, List, Tuple
from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, func

from app.models.ledger import (
    Wallet, LedgerAccount, LedgerTransaction, LedgerEntry,
    AccountType, TransactionType
)
from app.services.ledger_service import LedgerService, InvariantViolationException


class WalletException(Exception):
    """Base wallet exceptions."""
    pass


class InsufficientBalanceException(WalletException):
    """Raised when withdrawal/trade exceeds available balance."""
    pass


class WalletNotFound(WalletException):
    """Raised when wallet does not exist."""
    pass


class WalletService:
    """
    Service for managing custodial wallets.
    
    Each wallet maintains:
    1. CASH ledger account - user's spendable balance
    2. ESCROW ledger account - funds in transit or pending
    
    The system also maintains:
    1. TREASURY account per asset - company's total holdings
    2. EXPENSE account per asset - fees collected
    """

    def __init__(self, db: Session, ledger_service: LedgerService):
        """Initialize with database session and ledger service."""
        self.db = db
        self.ledger = ledger_service

    def create_wallet(
        self,
        user_id: UUID,
        asset: str,
        initial_balance: Decimal = Decimal('0')
    ) -> Wallet:
        """
        Create a new custodial wallet for a user and asset.
        
        Creates:
        1. Wallet record
        2. Underlying ledger accounts (CASH, ESCROW)
        3. Initial entries if initial_balance > 0
        
        Args:
            user_id: User who owns wallet
            asset: Asset type (BTC, USDT, ETH)
            initial_balance: Optional initial deposit
            
        Returns:
            Created Wallet object
        """
        try:
            # Create or get ledger accounts
            cash_account = self.ledger.get_or_create_account(
                user_id=user_id,
                asset=asset,
                account_type=AccountType.CASH
            )
            
            escrow_account = self.ledger.get_or_create_account(
                user_id=user_id,
                asset=asset,
                account_type=AccountType.ESCROW
            )
            
            # Create wallet
            wallet = Wallet(
                user_id=user_id,
                asset=asset,
                cash_account_id=cash_account.account_id,
                escrow_account_id=escrow_account.account_id,
                status="ACTIVE"
            )
            self.db.add(wallet)
            self.db.commit()
            
            # If initial balance provided, deposit it
            if initial_balance > 0:
                self._initial_deposit(wallet, initial_balance)
            
            return wallet
            
        except Exception as e:
            self.db.rollback()
            raise WalletException(f"Failed to create wallet: {str(e)}")

    def _initial_deposit(self, wallet: Wallet, amount: Decimal):
        """
        Internal: Process initial deposit to wallet.
        
        Creates balanced transaction:
        - TREASURY DEBIT (company funding wallet)
        - User CASH CREDIT (user receives funds)
        
        Args:
            wallet: Wallet to deposit to
            amount: Amount to deposit
        """
        # Get or create company treasury account
        treasury_account = self.ledger.get_or_create_account(
            user_id=None,  # Company account
            asset=wallet.asset,
            account_type=AccountType.TREASURY
        )
        
        # Create balanced transaction
        self.ledger.create_transaction(
            entries=[
                {
                    'account_id': treasury_account.account_id,
                    'debit_amount': amount,
                    'credit_amount': None
                },
                {
                    'account_id': wallet.cash_account_id,
                    'debit_amount': None,
                    'credit_amount': amount
                }
            ],
            reference_type=TransactionType.DEPOSIT,
            external_reference=f"initial-{wallet.wallet_id}",
            idempotency_key=f"init-{wallet.wallet_id}",
            description=f"Initial wallet deposit: {amount} {wallet.asset}",
            asset=wallet.asset
        )

    def get_wallet(self, user_id: UUID, asset: str) -> Optional[Wallet]:
        """
        Get wallet for user and asset.
        
        Args:
            user_id: User ID
            asset: Asset type
            
        Returns:
            Wallet if found, None otherwise
        """
        return self.db.query(Wallet).filter(
            and_(
                Wallet.user_id == user_id,
                Wallet.asset == asset,
                Wallet.status == "ACTIVE"
            )
        ).first()

    def get_or_create_wallet(self, user_id: UUID, asset: str) -> Wallet:
        """
        Get existing wallet or create if not exists.
        
        Args:
            user_id: User ID
            asset: Asset type
            
        Returns:
            Wallet (existing or newly created)
        """
        wallet = self.get_wallet(user_id, asset)
        if wallet is None:
            wallet = self.create_wallet(user_id, asset)
        return wallet

    def get_wallet_balance(self, user_id: UUID, asset: str) -> Decimal:
        """
        Get total balance for user's wallet (spendable + escrowed).
        
        Balance = CASH balance + ESCROW balance
        
        Args:
            user_id: User ID
            asset: Asset type
            
        Returns:
            Total balance as Decimal
        """
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            return Decimal('0')
        
        cash_balance = self.ledger.get_account_balance(wallet.cash_account_id)
        escrow_balance = self.ledger.get_account_balance(wallet.escrow_account_id)
        
        return cash_balance + escrow_balance

    def get_available_balance(self, user_id: UUID, asset: str) -> Decimal:
        """
        Get available (spendable) balance for wallet.
        
        Available = CASH balance (excludes ESCROW)
        
        Args:
            user_id: User ID
            asset: Asset type
            
        Returns:
            Available balance as Decimal
        """
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            return Decimal('0')
        
        return self.ledger.get_account_balance(wallet.cash_account_id)

    def get_escrow_balance(self, user_id: UUID, asset: str) -> Decimal:
        """
        Get escrowed balance (funds in transit/pending).
        
        Args:
            user_id: User ID
            asset: Asset type
            
        Returns:
            Escrow balance as Decimal
        """
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            return Decimal('0')
        
        return self.ledger.get_account_balance(wallet.escrow_account_id)

    def simulate_deposit(
        self,
        user_id: UUID,
        asset: str,
        amount: Decimal
    ) -> Tuple[bool, str, List[Dict]]:
        """
        Simulate a deposit to check if it would succeed.
        
        Does NOT modify database - just validates the transaction would balance.
        
        Args:
            user_id: User receiving deposit
            asset: Asset type
            amount: Amount to deposit
            
        Returns:
            Tuple of (success, error_message, entries_preview)
        """
        if amount <= 0:
            return False, "Amount must be positive", []
        
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            return False, f"Wallet not found for user {user_id}, asset {asset}", []
        
        # Get company treasury account
        treasury_account = self.ledger.get_account(
            user_id=None,
            asset=asset,
            account_type=AccountType.TREASURY
        )
        
        if not treasury_account:
            return False, f"No treasury account for asset {asset}", []
        
        # Build entries (no DB changes)
        entries = [
            {
                'account_id': treasury_account.account_id,
                'debit_amount': amount,
                'credit_amount': None,
                'preview': f"Treasury DEBIT {amount}"
            },
            {
                'account_id': wallet.cash_account_id,
                'debit_amount': None,
                'credit_amount': amount,
                'preview': f"User CASH CREDIT {amount}"
            }
        ]
        
        # Validate totals would balance
        total_debits = sum(Decimal(str(e.get('debit_amount') or 0)) for e in entries)
        total_credits = sum(Decimal(str(e.get('credit_amount') or 0)) for e in entries)
        
        if total_debits != total_credits:
            return False, f"Would not balance: debits={total_debits}, credits={total_credits}", entries
        
        return True, "", entries

    def deposit(
        self,
        user_id: UUID,
        asset: str,
        amount: Decimal,
        external_reference: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> LedgerTransaction:
        """
        Post a deposit to a wallet.
        
        Creates balanced transaction:
        - TREASURY DEBIT
        - User CASH CREDIT
        
        Args:
            user_id: User receiving deposit
            asset: Asset type
            amount: Amount to deposit
            external_reference: External TX ID (blockchain hash, etc.)
            idempotency_key: Unique key to prevent duplicate posting
            
        Returns:
            Created LedgerTransaction
            
        Raises:
            WalletException: If wallet not found or operation fails
        """
        if amount <= 0:
            raise WalletException("Deposit amount must be positive")
        
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            raise WalletException(f"Wallet not found for {user_id}/{asset}")
        
        # Get or create treasury account
        treasury_account = self.ledger.get_or_create_account(
            user_id=None,
            asset=asset,
            account_type=AccountType.TREASURY
        )
        
        # Post transaction to ledger
        return self.ledger.create_transaction(
            entries=[
                {
                    'account_id': treasury_account.account_id,
                    'debit_amount': amount,
                    'credit_amount': None
                },
                {
                    'account_id': wallet.cash_account_id,
                    'debit_amount': None,
                    'credit_amount': amount
                }
            ],
            reference_type=TransactionType.DEPOSIT,
            external_reference=external_reference,
            idempotency_key=idempotency_key,
            description=f"Deposit {amount} {asset} to user {user_id}",
            asset=asset
        )

    def request_withdrawal(
        self,
        user_id: UUID,
        asset: str,
        amount: Decimal,
        destination: Optional[str] = None,
        external_reference: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> Tuple[LedgerTransaction, str]:
        """
        Request a withdrawal from wallet.
        
        Creates balanced transaction:
        - User CASH DEBIT (funds removed from spendable)
        - User ESCROW CREDIT (funds held for withdrawal)
        
        Withdrawal status = PENDING until confirmed on-chain.
        
        Args:
            user_id: User requesting withdrawal
            asset: Asset type
            amount: Amount to withdraw
            destination: Target address/account
            external_reference: External reference ID
            idempotency_key: Unique key to prevent duplicates
            
        Returns:
            Tuple of (LedgerTransaction, withdrawal_request_id)
            
        Raises:
            InsufficientBalanceException: If balance insufficient
            WalletException: If wallet not found or operation fails
        """
        if amount <= 0:
            raise WalletException("Withdrawal amount must be positive")
        
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            raise WalletException(f"Wallet not found for {user_id}/{asset}")
        
        # Check available balance
        available = self.get_available_balance(user_id, asset)
        if available < amount:
            raise InsufficientBalanceException(
                f"Insufficient balance. Available: {available}, Requested: {amount}"
            )
        
        # Post transaction: move from CASH to ESCROW
        withdrawal_id = str(uuid4())
        
        transaction = self.ledger.create_transaction(
            entries=[
                {
                    'account_id': wallet.cash_account_id,
                    'debit_amount': amount,
                    'credit_amount': None
                },
                {
                    'account_id': wallet.escrow_account_id,
                    'debit_amount': None,
                    'credit_amount': amount
                }
            ],
            reference_type=TransactionType.WITHDRAWAL,
            external_reference=external_reference or destination,
            idempotency_key=idempotency_key or withdrawal_id,
            description=f"Withdrawal request: {amount} {asset} to {destination}",
            asset=asset
        )
        
        return transaction, withdrawal_id

    def confirm_withdrawal(
        self,
        user_id: UUID,
        asset: str,
        withdrawal_id: str,
        external_reference: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> LedgerTransaction:
        """
        Confirm a withdrawal (funds are now on-chain).
        
        Creates balanced transaction:
        - User ESCROW DEBIT (funds released from holding)
        - Treasury CREDIT (company sends to user)
        
        Args:
            user_id: User confirming withdrawal
            asset: Asset type
            withdrawal_id: Original withdrawal request ID
            external_reference: Blockchain TX hash
            idempotency_key: Unique key for confirmation
            
        Returns:
            Confirmation LedgerTransaction
        """
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            raise WalletException(f"Wallet not found for {user_id}/{asset}")
        
        # Get treasury account
        treasury_account = self.ledger.get_or_create_account(
            user_id=None,
            asset=asset,
            account_type=AccountType.TREASURY
        )
        
        # Note: In real system would check escrow balance first
        # For now, we'll rely on the ledger to validate
        
        # Get original withdrawal amount from external reference
        # This is simplified - real system would query withdrawal record
        original_txn = self.db.query(LedgerTransaction).filter(
            LedgerTransaction.external_reference == withdrawal_id
        ).first()
        
        if not original_txn:
            raise WalletException(f"Withdrawal {withdrawal_id} not found")
        
        # Get the debit amount from original escrow transaction
        entries = self.ledger.get_transaction_entries(original_txn.transaction_id)
        amount = None
        for entry in entries:
            if entry.account_id == wallet.escrow_account_id and entry.debit_amount > 0:
                amount = entry.debit_amount
                break
        
        if not amount:
            raise WalletException(f"Could not determine withdrawal amount")
        
        # Post confirmation transaction
        return self.ledger.create_transaction(
            entries=[
                {
                    'account_id': wallet.escrow_account_id,
                    'debit_amount': amount,
                    'credit_amount': None
                },
                {
                    'account_id': treasury_account.account_id,
                    'debit_amount': None,
                    'credit_amount': amount
                }
            ],
            reference_type=TransactionType.WITHDRAWAL,
            external_reference=external_reference,
            idempotency_key=idempotency_key,
            description=f"Withdrawal confirmed: {amount} {asset}",
            asset=asset
        )

    def get_wallet_activity(
        self,
        user_id: UUID,
        asset: str,
        limit: int = 50
    ) -> Dict[str, List]:
        """
        Get recent activity for a wallet.
        
        Returns activity from both CASH and ESCROW accounts.
        
        Args:
            user_id: User ID
            asset: Asset type
            limit: Max entries to return
            
        Returns:
            Dict with 'cash_activity' and 'escrow_activity' lists
        """
        wallet = self.get_wallet(user_id, asset)
        if not wallet:
            return {'cash_activity': [], 'escrow_activity': []}
        
        cash_history = self.ledger.get_account_history(wallet.cash_account_id, limit)
        escrow_history = self.ledger.get_account_history(wallet.escrow_account_id, limit)
        
        return {
            'cash_activity': cash_history,
            'escrow_activity': escrow_history
        }

    def get_all_user_wallets(self, user_id: UUID) -> List[Wallet]:
        """
        Get all active wallets for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of Wallet objects
        """
        return self.db.query(Wallet).filter(
            and_(
                Wallet.user_id == user_id,
                Wallet.status == "ACTIVE"
            )
        ).all()

    def get_user_portfolio_summary(self, user_id: UUID) -> Dict[str, Dict]:
        """
        Get summary of all user's wallets and balances.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict with format:
            {
                'BTC': {'available': Decimal, 'escrow': Decimal, 'total': Decimal},
                'USDT': {...},
                ...
            }
        """
        wallets = self.get_all_user_wallets(user_id)
        
        summary = {}
        for wallet in wallets:
            available = self.get_available_balance(user_id, wallet.asset)
            escrow = self.get_escrow_balance(user_id, wallet.asset)
            total = available + escrow
            
            summary[wallet.asset] = {
                'available': str(available),
                'escrow': str(escrow),
                'total': str(total)
            }
        
        return summary

