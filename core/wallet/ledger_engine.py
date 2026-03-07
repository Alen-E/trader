"""
Phase 5.2: Custodial Wallet & Double-Entry Ledger

Virtual user wallets with single-source-of-truth ledger.

CRITICAL PRINCIPLE:
  Wallet shows balances.
  Ledger CHANGES balances.
  Ledger is SINGLE SOURCE OF TRUTH.

No direct balance mutations - all changes via ledger entries.
Double-entry accounting ensures integrity.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Tuple
from uuid import uuid4

logger = logging.getLogger(__name__)


class LedgerAccount(str, Enum):
    """
    Chart of accounts for double-entry bookkeeping.
    
    Assets:
      USER_AVAILABLE   - User has cash available to trade
      USER_LOCKED      - User has cash locked in open positions
      
    Liabilities/Equity:
      EXCHANGE_MARGIN  - Margin posted at exchange
      EXCHANGE_SPOT    - Spot holdings at exchange
      
    Equity:
      PLATFORM_FEES    - Fees owed to platform
      WITHDRAW_PENDING - User withdrawal being processed
    """
    
    # Assets
    USER_AVAILABLE = "USER_AVAILABLE"
    USER_LOCKED = "USER_LOCKED"
    
    # Liabilities
    EXCHANGE_MARGIN = "EXCHANGE_MARGIN"
    EXCHANGE_SPOT = "EXCHANGE_SPOT"
    
    # Equity
    PLATFORM_FEES = "PLATFORM_FEES"
    WITHDRAW_PENDING = "WITHDRAW_PENDING"


class LedgerEntryType(str, Enum):
    """Types of ledger entries."""
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRADE_BUY = "TRADE_BUY"
    TRADE_SELL = "TRADE_SELL"
    FEE_CHARGED = "FEE_CHARGED"
    FEE_REBATE = "FEE_REBATE"
    REALIZATION = "REALIZATION"  # PnL realization
    TRANSFER = "TRANSFER"
    RECONCILIATION = "RECONCILIATION"


@dataclass(frozen=True)
class LedgerEntry:
    """
    Immutable double-entry ledger entry.
    
    CRITICAL: FROZEN (immutable) after creation.
    """
    entry_id: str = field(default_factory=lambda: str(uuid4()))
    user_id: str = ""
    asset: str = "USD"  # BTC, ETH, USDT, etc.
    
    # Double-entry accounts
    debit_account: LedgerAccount = LedgerAccount.USER_AVAILABLE
    credit_account: LedgerAccount = LedgerAccount.EXCHANGE_SPOT
    amount: Decimal = Decimal("0")
    
    # Reason for entry
    entry_type: LedgerEntryType = LedgerEntryType.TRANSFER
    reason: str = ""
    
    # Linkage to events
    linked_event_id: Optional[str] = None  # Links to EventBus event
    linked_order_id: Optional[str] = None  # Links to order
    linked_trade_id: Optional[str] = None  # Links to trade/fill
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""  # Admin or system user
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for storage/audit."""
        return {
            "entry_id": self.entry_id,
            "user_id": self.user_id,
            "asset": self.asset,
            "debit_account": self.debit_account.value,
            "credit_account": self.credit_account.value,
            "amount": str(self.amount),
            "entry_type": self.entry_type.value,
            "reason": self.reason,
            "linked_event_id": self.linked_event_id,
            "linked_order_id": self.linked_order_id,
            "linked_trade_id": self.linked_trade_id,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
        }


@dataclass
class Wallet:
    """
    Virtual user wallet (derived from ledger).
    
    Key principle: Balances are CALCULATED from ledger,
    not stored separately.
    """
    wallet_id: str = field(default_factory=lambda: str(uuid4()))
    user_id: str = ""
    asset: str = "USD"
    
    # Derived from ledger (recalculated on demand)
    available_balance: Decimal = Decimal("0")
    locked_balance: Decimal = Decimal("0")
    pending_withdrawal: Decimal = Decimal("0")
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_reconciled_at: Optional[datetime] = None
    
    @property
    def total_balance(self) -> Decimal:
        """Total balance across all states."""
        return self.available_balance + self.locked_balance + self.pending_withdrawal
    
    def to_dict(self) -> Dict:
        """Safe export (no internal state)."""
        return {
            "wallet_id": self.wallet_id,
            "user_id": self.user_id,
            "asset": self.asset,
            "available_balance": str(self.available_balance),
            "locked_balance": str(self.locked_balance),
            "pending_withdrawal": str(self.pending_withdrawal),
            "total_balance": str(self.total_balance),
        }


class DoubleEntryLedger:
    """
    Double-entry bookkeeping system.
    
    CRITICAL PRINCIPLE:
      Every transaction Debits one account and Credits another.
      Assets = Liabilities + Equity (always balanced)
      
    This ensures integrity and auditability.
    """
    
    def __init__(self):
        """Initialize ledger."""
        self.entries: List[LedgerEntry] = []
        self.wallets: Dict[str, Wallet] = {}  # (user_id, asset) -> Wallet
        logger.info("DoubleEntryLedger initialized")
    
    # ========================================================================
    # DOUBLE-ENTRY OPERATIONS
    # ========================================================================
    
    def record_entry(
        self,
        user_id: str,
        asset: str,
        debit_account: LedgerAccount,
        credit_account: LedgerAccount,
        amount: Decimal,
        entry_type: LedgerEntryType,
        reason: str = "",
        linked_event_id: Optional[str] = None,
        linked_order_id: Optional[str] = None,
        created_by: str = "system",
    ) -> str:
        """
        Record a double-entry transaction.
        
        Rule: Debits = Credits (always balanced)
        
        Args:
            user_id: User ID
            asset: Asset code (USD, BTC, etc.)
            debit_account: Account to debit
            credit_account: Account to credit
            amount: Transaction amount
            entry_type: Type of entry
            reason: Human-readable reason
            linked_event_id: Link to EventBus event
            linked_order_id: Link to order
            created_by: Admin user who created entry
            
        Returns:
            Entry ID
            
        Raises:
            ValueError: If entry would make account negative
        """
        # Validate
        if amount <= 0:
            raise ValueError(f"Amount must be positive: {amount}")
        
        if debit_account == credit_account:
            raise ValueError("Cannot debit and credit same account")
        
        # Check if operation is valid
        # (some combinations are invalid, e.g., can't debit EXCHANGE_SPOT from USER)
        self._validate_entry(user_id, asset, debit_account, credit_account, amount)
        
        # Create immutable entry
        entry = LedgerEntry(
            user_id=user_id,
            asset=asset,
            debit_account=debit_account,
            credit_account=credit_account,
            amount=amount,
            entry_type=entry_type,
            reason=reason,
            linked_event_id=linked_event_id,
            linked_order_id=linked_order_id,
            created_at=datetime.utcnow(),
            created_by=created_by,
        )
        
        # Append (append-only)
        self.entries.append(entry)
        
        # Update wallet (derive balances)
        self._update_wallet(user_id, asset)
        
        logger.info(
            f"Ledger entry recorded: {user_id} {asset} "
            f"{debit_account.value} -> {credit_account.value} {amount}"
        )
        
        return entry.entry_id
    
    def _validate_entry(
        self,
        user_id: str,
        asset: str,
        debit_account: LedgerAccount,
        credit_account: LedgerAccount,
        amount: Decimal,
    ) -> None:
        """Validate that entry won't violate constraints."""
        
        # Get current balances
        balances = self._get_account_balances(user_id, asset)
        
        # Check if debit account has sufficient balance
        debit_balance = balances.get(debit_account, Decimal("0"))
        if debit_balance < amount:
            raise ValueError(
                f"Insufficient balance in {debit_account.value}: "
                f"have {debit_balance}, need {amount}"
            )
    
    def _update_wallet(self, user_id: str, asset: str) -> None:
        """Recalculate wallet balances from ledger."""
        wallet_key = (user_id, asset)
        
        # Get wallet or create
        if wallet_key not in self.wallets:
            self.wallets[wallet_key] = Wallet(user_id=user_id, asset=asset)
        
        wallet = self.wallets[wallet_key]
        
        # Calculate balances by summing ledger entries
        available = Decimal("0")
        locked = Decimal("0")
        pending = Decimal("0")
        
        for entry in self.entries:
            if entry.user_id != user_id or entry.asset != asset:
                continue
            
            # Debit increases account, Credit decreases
            if entry.debit_account == LedgerAccount.USER_AVAILABLE:
                available += entry.amount
            elif entry.credit_account == LedgerAccount.USER_AVAILABLE:
                available -= entry.amount
            
            if entry.debit_account == LedgerAccount.USER_LOCKED:
                locked += entry.amount
            elif entry.credit_account == LedgerAccount.USER_LOCKED:
                locked -= entry.amount
            
            if entry.debit_account == LedgerAccount.WITHDRAW_PENDING:
                pending += entry.amount
            elif entry.credit_account == LedgerAccount.WITHDRAW_PENDING:
                pending -= entry.amount
        
        # Ensure non-negative (should be guaranteed by validation)
        wallet.available_balance = max(available, Decimal("0"))
        wallet.locked_balance = max(locked, Decimal("0"))
        wallet.pending_withdrawal = max(pending, Decimal("0"))
        wallet.last_reconciled_at = datetime.utcnow()
    
    def _get_account_balances(
        self,
        user_id: str,
        asset: str,
    ) -> Dict[LedgerAccount, Decimal]:
        """
        Get all account balances for user+asset.
        
        Returns:
            Dict of account -> balance
        """
        balances = {account: Decimal("0") for account in LedgerAccount}
        
        for entry in self.entries:
            if entry.user_id != user_id or entry.asset != asset:
                continue
            
            # Double-entry: debit increases, credit decreases
            balances[entry.debit_account] += entry.amount
            balances[entry.credit_account] -= entry.amount
        
        return balances
    
    # ========================================================================
    # WALLET OPERATIONS
    # ========================================================================
    
    def get_wallet(self, user_id: str, asset: str) -> Wallet:
        """Get wallet (create if not exists)."""
        wallet_key = (user_id, asset)
        if wallet_key not in self.wallets:
            self.wallets[wallet_key] = Wallet(user_id=user_id, asset=asset)
            self._update_wallet(user_id, asset)
        return self.wallets[wallet_key]
    
    def get_all_wallets(self, user_id: str) -> List[Wallet]:
        """Get all wallets for user."""
        return [w for w in self.wallets.values() if w.user_id == user_id]
    
    # ========================================================================
    # DEPOSIT / WITHDRAWAL
    # ========================================================================
    
    def record_deposit(
        self,
        user_id: str,
        asset: str,
        amount: Decimal,
        deposit_address: str = "",
        tx_hash: str = "",
    ) -> str:
        """
        Record deposit (blockchain confirmed).
        
        Args:
            user_id: User ID
            asset: Asset code (USD, BTC, etc.)
            amount: Deposit amount
            deposit_address: Blockchain address
            tx_hash: Transaction hash
            
        Returns:
            Entry ID
        """
        return self.record_entry(
            user_id=user_id,
            asset=asset,
            debit_account=LedgerAccount.EXCHANGE_SPOT,
            credit_account=LedgerAccount.USER_AVAILABLE,
            amount=amount,
            entry_type=LedgerEntryType.DEPOSIT,
            reason=f"Deposit {amount} {asset}",
            linked_event_id=tx_hash,
        )
    
    def request_withdrawal(
        self,
        user_id: str,
        asset: str,
        amount: Decimal,
        withdrawal_address: str,
    ) -> str:
        """
        Request withdrawal (locks funds, awaiting approval).
        
        Args:
            user_id: User ID
            asset: Asset code
            amount: Withdrawal amount
            withdrawal_address: Destination address
            
        Returns:
            Entry ID
        """
        # Lock funds from available to pending
        return self.record_entry(
            user_id=user_id,
            asset=asset,
            debit_account=LedgerAccount.USER_AVAILABLE,
            credit_account=LedgerAccount.WITHDRAW_PENDING,
            amount=amount,
            entry_type=LedgerEntryType.WITHDRAWAL,
            reason=f"Withdrawal request {amount} {asset} to {withdrawal_address}",
        )
    
    def approve_withdrawal(
        self,
        user_id: str,
        asset: str,
        amount: Decimal,
        tx_hash: str = "",
    ) -> str:
        """
        Approve withdrawal (moves from pending to exchange).
        
        Args:
            user_id: User ID
            asset: Asset code
            amount: Withdrawal amount
            tx_hash: Blockchain transaction hash
            
        Returns:
            Entry ID
        """
        # Move from pending to exchange (removed from user's accounts)
        return self.record_entry(
            user_id=user_id,
            asset=asset,
            debit_account=LedgerAccount.WITHDRAW_PENDING,
            credit_account=LedgerAccount.EXCHANGE_SPOT,
            amount=amount,
            entry_type=LedgerEntryType.WITHDRAWAL,
            reason=f"Withdrawal approved {amount} {asset}",
            linked_event_id=tx_hash,
        )
    
    def deny_withdrawal(
        self,
        user_id: str,
        asset: str,
        amount: Decimal,
        reason: str = "",
    ) -> str:
        """
        Deny withdrawal (moves funds back to available).
        
        Args:
            user_id: User ID
            asset: Asset code
            amount: Withdrawal amount
            reason: Reason for denial
            
        Returns:
            Entry ID
        """
        return self.record_entry(
            user_id=user_id,
            asset=asset,
            debit_account=LedgerAccount.WITHDRAW_PENDING,
            credit_account=LedgerAccount.USER_AVAILABLE,
            amount=amount,
            entry_type=LedgerEntryType.WITHDRAWAL,
            reason=f"Withdrawal denied: {reason}",
        )
    
    # ========================================================================
    # TRADE SETTLEMENT
    # ========================================================================
    
    def record_trade_execution(
        self,
        user_id: str,
        symbol: str,
        side: str,  # BUY or SELL
        quantity: Decimal,
        fill_price: Decimal,
        fee_amount: Decimal = Decimal("0"),
        fill_id: str = "",
    ) -> str:
        """
        Record trade execution from fill.
        
        Buy: USD -> BTC (debit BTC account, credit USD account)
        Sell: BTC -> USD (debit USD account, credit BTC account)
        
        Args:
            user_id: User ID
            symbol: Trading symbol (BTC/USD)
            side: BUY or SELL
            quantity: Trade quantity
            fill_price: Execution price
            fee_amount: Fee charged
            fill_id: Link to fill event
            
        Returns:
            Entry ID of main trade
        """
        # Parse symbol
        base, quote = symbol.split("/")
        notional = quantity * fill_price
        
        if side.upper() == "BUY":
            # Debit base asset, credit quote asset
            entry_id = self.record_entry(
                user_id=user_id,
                asset=base,
                debit_account=LedgerAccount.EXCHANGE_SPOT,
                credit_account=LedgerAccount.USER_AVAILABLE,
                amount=quantity,
                entry_type=LedgerEntryType.TRADE_BUY,
                reason=f"Buy {quantity} {base} @ {fill_price}",
                linked_event_id=fill_id,
            )
            
            # Also debit quote asset
            self.record_entry(
                user_id=user_id,
                asset=quote,
                debit_account=LedgerAccount.USER_AVAILABLE,
                credit_account=LedgerAccount.EXCHANGE_SPOT,
                amount=notional,
                entry_type=LedgerEntryType.TRADE_BUY,
                reason=f"Pay {notional} {quote} for {quantity} {base}",
                linked_event_id=fill_id,
            )
        else:  # SELL
            # Debit quote asset, credit base asset
            entry_id = self.record_entry(
                user_id=user_id,
                asset=quote,
                debit_account=LedgerAccount.EXCHANGE_SPOT,
                credit_account=LedgerAccount.USER_AVAILABLE,
                amount=notional,
                entry_type=LedgerEntryType.TRADE_SELL,
                reason=f"Sell {quantity} {base} for {notional} {quote}",
                linked_event_id=fill_id,
            )
            
            # Also credit base asset
            self.record_entry(
                user_id=user_id,
                asset=base,
                debit_account=LedgerAccount.USER_AVAILABLE,
                credit_account=LedgerAccount.EXCHANGE_SPOT,
                amount=quantity,
                entry_type=LedgerEntryType.TRADE_SELL,
                reason=f"Sell {quantity} {base}",
                linked_event_id=fill_id,
            )
        
        # Record fee separately
        if fee_amount > 0:
            self.record_entry(
                user_id=user_id,
                asset=quote,
                debit_account=LedgerAccount.USER_AVAILABLE,
                credit_account=LedgerAccount.PLATFORM_FEES,
                amount=fee_amount,
                entry_type=LedgerEntryType.FEE_CHARGED,
                reason=f"Trade fee {fee_amount} {quote}",
                linked_event_id=fill_id,
            )
        
        return entry_id
    
    # ========================================================================
    # RECONCILIATION
    # ========================================================================
    
    def reconcile(self) -> Tuple[bool, Dict]:
        """
        Daily reconciliation: Verify Assets = Liabilities + Equity.
        
        Returns:
            (is_reconciled: bool, details: dict with status)
        """
        # Sum all accounts
        account_totals = {account: Decimal("0") for account in LedgerAccount}
        
        for entry in self.entries:
            account_totals[entry.debit_account] += entry.amount
            account_totals[entry.credit_account] -= entry.amount
        
        # Assets
        assets = (
            account_totals[LedgerAccount.USER_AVAILABLE] +
            account_totals[LedgerAccount.USER_LOCKED] +
            account_totals[LedgerAccount.EXCHANGE_MARGIN] +
            account_totals[LedgerAccount.EXCHANGE_SPOT]
        )
        
        # Liabilities + Equity
        liabilities_equity = (
            account_totals[LedgerAccount.PLATFORM_FEES] +
            account_totals[LedgerAccount.WITHDRAW_PENDING]
        )
        
        is_balanced = assets == liabilities_equity
        
        logger.info(
            f"Reconciliation: Assets={assets}, L+E={liabilities_equity}, "
            f"Balanced={is_balanced}"
        )
        
        return is_balanced, {
            "assets": str(assets),
            "liabilities_equity": str(liabilities_equity),
            "is_balanced": is_balanced,
            "account_totals": {k.value: str(v) for k, v in account_totals.items()},
        }
    
    # ========================================================================
    # REPORTING
    # ========================================================================
    
    def get_entries_for_user(self, user_id: str, limit: int = 1000) -> List[LedgerEntry]:
        """Get ledger entries for user."""
        entries = [e for e in self.entries if e.user_id == user_id]
        return sorted(entries, key=lambda x: x.created_at, reverse=True)[:limit]
    
    def get_entries_by_type(
        self,
        user_id: str,
        entry_type: LedgerEntryType,
    ) -> List[LedgerEntry]:
        """Get entries of specific type for user."""
        return [e for e in self.entries 
                if e.user_id == user_id and e.entry_type == entry_type]
