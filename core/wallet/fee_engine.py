"""
Phase 5.3: Performance Fee Engine

Calculate and track performance fees based on high-water mark.

PHILOSOPHY:
  "Fees are earned, not extracted."
  Only charge fees on NEW profits above the high-water mark.

Features:
  - High-water mark tracking per strategy/user
  - Losses carried forward (no fee until recovered)
  - Per-strategy fee attribution
  - Segregated fee wallet
  - Transparent fee reports
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PerformanceFeeConfig:
    """Configuration for performance fees."""
    
    fee_rate: Decimal = Decimal("0.20")  # 20% performance fee
    high_water_mark_period: str = "monthly"  # daily, weekly, monthly, yearly
    min_profit_for_fee: Decimal = Decimal("0")  # Don't charge if profit < this
    lookback_days: int = 730  # 2 years for HWM history
    
    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "fee_rate": str(self.fee_rate),
            "high_water_mark_period": self.high_water_mark_period,
            "min_profit_for_fee": str(self.min_profit_for_fee),
            "lookback_days": self.lookback_days,
        }


@dataclass(frozen=True)
class HighWaterMark:
    """
    High-water mark snapshot for strategy/user.
    
    This is the highest portfolio value the user achieved.
    Fees are only charged on gains above this.
    """
    hwm_id: str = field(default_factory=lambda: str(uuid4()))
    user_id: str = ""
    strategy_id: Optional[str] = None  # None = global HWM
    asset: str = "USD"
    
    # The HWM value
    value: Decimal = Decimal("0")
    
    # When this was set
    recorded_at: datetime = field(default_factory=datetime.utcnow)
    period: str = ""  # "2024-01" for monthly
    
    # Metadata
    portfolio_value: Decimal = Decimal("0")  # Portfolio value when HWM set
    reason: str = ""  # Why HWM was set


@dataclass(frozen=True)
class PerformanceFeeCharge:
    """
    Immutable record of a performance fee charge.
    
    CRITICAL: Frozen, immutable, auditable.
    """
    charge_id: str = field(default_factory=lambda: str(uuid4()))
    user_id: str = ""
    strategy_id: Optional[str] = None
    asset: str = "USD"
    
    # Fee calculation
    period: str = ""  # "2024-01" for monthly
    portfolio_value: Decimal = Decimal("0")
    high_water_mark: Decimal = Decimal("0")
    profit: Decimal = Decimal("0")  # portfolio_value - hwm
    fee_rate: Decimal = Decimal("0.20")
    fee_charged: Decimal = Decimal("0")
    
    # Status
    is_realized: bool = False  # True after ledger entry confirmed
    
    # Metadata
    calculated_at: datetime = field(default_factory=datetime.utcnow)
    description: str = ""


class PerformanceFeeEngine:
    """
    High-water mark fee calculation and tracking.
    
    CRITICAL: All charges immutable. Fees only on NEW profits.
    """
    
    def __init__(self, config: PerformanceFeeConfig = None):
        """Initialize fee engine."""
        self.config = config or PerformanceFeeConfig()
        self.high_water_marks: Dict[str, HighWaterMark] = {}  # hwm_key -> HWM
        self.fee_charges: List[PerformanceFeeCharge] = []  # Immutable list
        self.fee_wallet: Dict[str, Decimal] = {}  # asset -> balance
        logger.info(f"PerformanceFeeEngine initialized (rate: {self.config.fee_rate})")
    
    # ========================================================================
    # HIGH-WATER MARK MANAGEMENT
    # ========================================================================
    
    def get_high_water_mark(
        self,
        user_id: str,
        strategy_id: Optional[str] = None,
        asset: str = "USD",
    ) -> Optional[HighWaterMark]:
        """
        Get current high-water mark for user+strategy.
        
        Args:
            user_id: User ID
            strategy_id: Strategy ID (None = global)
            asset: Asset code
            
        Returns:
            HighWaterMark or None if not set
        """
        hwm_key = self._hwm_key(user_id, strategy_id, asset)
        return self.high_water_marks.get(hwm_key)
    
    def set_high_water_mark(
        self,
        user_id: str,
        portfolio_value: Decimal,
        strategy_id: Optional[str] = None,
        asset: str = "USD",
        reason: str = "",
    ) -> str:
        """
        Set or update high-water mark if current portfolio value exceeds it.
        
        Args:
            user_id: User ID
            portfolio_value: Current portfolio value
            strategy_id: Strategy ID (None = global)
            asset: Asset code
            reason: Reason for setting HWM
            
        Returns:
            HWM ID
        """
        hwm_key = self._hwm_key(user_id, strategy_id, asset)
        
        # Get current HWM
        current_hwm = self.high_water_marks.get(hwm_key)
        current_value = current_hwm.value if current_hwm else Decimal("0")
        
        # Only update if new value exceeds current
        if portfolio_value > current_value:
            hwm = HighWaterMark(
                user_id=user_id,
                strategy_id=strategy_id,
                asset=asset,
                value=portfolio_value,
                portfolio_value=portfolio_value,
                reason=reason,
                period=self._get_period(),
            )
            
            self.high_water_marks[hwm_key] = hwm
            
            logger.info(
                f"High-water mark set for {user_id}/{strategy_id}: "
                f"{portfolio_value} {asset}"
            )
            
            return hwm.hwm_id
        
        return current_hwm.hwm_id if current_hwm else ""
    
    # ========================================================================
    # FEE CALCULATION
    # ========================================================================
    
    def calculate_performance_fee(
        self,
        user_id: str,
        portfolio_value: Decimal,
        strategy_id: Optional[str] = None,
        asset: str = "USD",
        period: Optional[str] = None,
    ) -> Optional[PerformanceFeeCharge]:
        """
        Calculate performance fee for current period.
        
        Algorithm:
          1. Get high-water mark (previous best value)
          2. Calculate profit = portfolio_value - HWM
          3. If profit > 0, fee = profit * fee_rate
          4. Return immutable charge record
        
        Args:
            user_id: User ID
            portfolio_value: Current portfolio value
            strategy_id: Strategy ID (optional)
            asset: Asset code
            period: Specific period (e.g., "2024-01")
            
        Returns:
            PerformanceFeeCharge or None if no profit
        """
        hwm_key = self._hwm_key(user_id, strategy_id, asset)
        
        # Get HWM
        current_hwm = self.high_water_marks.get(hwm_key)
        hwm_value = current_hwm.value if current_hwm else Decimal("0")
        
        # Calculate profit
        profit = portfolio_value - hwm_value
        
        if profit <= self.config.min_profit_for_fee:
            # No profit, no fee
            return None
        
        # Calculate fee
        fee_amount = profit * self.config.fee_rate
        
        # Create immutable charge record
        charge = PerformanceFeeCharge(
            user_id=user_id,
            strategy_id=strategy_id,
            asset=asset,
            period=period or self._get_period(),
            portfolio_value=portfolio_value,
            high_water_mark=hwm_value,
            profit=profit,
            fee_rate=self.config.fee_rate,
            fee_charged=fee_amount,
            description=f"Performance fee for {user_id} "
                       f"({portfolio_value} above HWM {hwm_value})",
        )
        
        logger.info(
            f"Performance fee calculated: {user_id}/{strategy_id} "
            f"profit={profit} fee={fee_amount}"
        )
        
        return charge
    
    def apply_fee_charge(self, charge: PerformanceFeeCharge) -> str:
        """
        Apply fee charge (immutable record).
        
        Args:
            charge: PerformanceFeeCharge object
            
        Returns:
            Charge ID
        """
        # Append to ledger (append-only)
        self.fee_charges.append(charge)
        
        # Update fee wallet
        self.fee_wallet[charge.asset] = (
            self.fee_wallet.get(charge.asset, Decimal("0")) + charge.fee_charged
        )
        
        logger.info(
            f"Fee charge applied: {charge.charge_id} "
            f"{charge.fee_charged} {charge.asset}"
        )
        
        return charge.charge_id
    
    # ========================================================================
    # FEE REPORTING & VISIBILITY
    # ========================================================================
    
    def get_fee_report(
        self,
        user_id: str,
        strategy_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict:
        """
        Generate transparent fee report for user.
        
        Shows:
          - Total fees charged
          - Per-period breakdown
          - HWM history
          - Profit calculations
        
        Args:
            user_id: User ID
            strategy_id: Strategy ID (optional)
            start_date: Report start (optional)
            end_date: Report end (optional)
            
        Returns:
            Dictionary with fee details
        """
        # Filter charges
        charges = [
            c for c in self.fee_charges
            if c.user_id == user_id and
            (strategy_id is None or c.strategy_id == strategy_id)
        ]
        
        if start_date:
            charges = [c for c in charges if c.calculated_at >= start_date]
        if end_date:
            charges = [c for c in charges if c.calculated_at <= end_date]
        
        total_fees = sum(c.fee_charged for c in charges)
        total_profit = sum(c.profit for c in charges)
        
        period_breakdown = {}
        for charge in charges:
            period_breakdown[charge.period] = {
                "profit": str(charge.profit),
                "fee": str(charge.fee_charged),
                "hwm": str(charge.high_water_mark),
                "portfolio_value": str(charge.portfolio_value),
            }
        
        return {
            "user_id": user_id,
            "strategy_id": strategy_id,
            "total_fees": str(total_fees),
            "total_profit": str(total_profit),
            "average_fee_rate": str(self.config.fee_rate),
            "charges": len(charges),
            "period_breakdown": period_breakdown,
            "charge_records": [
                {
                    "charge_id": c.charge_id,
                    "period": c.period,
                    "profit": str(c.profit),
                    "fee": str(c.fee_charged),
                    "hwm": str(c.high_water_mark),
                    "calculated_at": c.calculated_at.isoformat(),
                }
                for c in sorted(charges, key=lambda x: x.calculated_at)
            ],
        }
    
    def get_total_fees_owed(self, user_id: str) -> Dict[str, Decimal]:
        """Get total fees owed by user (unrealized charges)."""
        unrealized = [c for c in self.fee_charges if not c.is_realized]
        
        totals = {}
        for charge in unrealized:
            if charge.user_id != user_id:
                continue
            
            totals[charge.asset] = totals.get(charge.asset, Decimal("0")) + charge.fee_charged
        
        return totals
    
    # ========================================================================
    # FEE WALLET
    # ========================================================================
    
    def get_fee_wallet_balance(self, asset: str = "USD") -> Decimal:
        """Get accumulated fees in wallet."""
        return self.fee_wallet.get(asset, Decimal("0"))
    
    def withdraw_fees(self, asset: str, amount: Decimal) -> str:
        """
        Withdraw fees from fee wallet.
        
        Args:
            asset: Asset code
            amount: Amount to withdraw
            
        Returns:
            Withdrawal ID
            
        Raises:
            ValueError: If insufficient balance
        """
        balance = self.fee_wallet.get(asset, Decimal("0"))
        
        if balance < amount:
            raise ValueError(
                f"Insufficient fee balance: have {balance}, need {amount}"
            )
        
        self.fee_wallet[asset] = balance - amount
        withdrawal_id = str(uuid4())
        
        logger.info(f"Fee withdrawal: {withdrawal_id} {amount} {asset}")
        
        return withdrawal_id
    
    # ========================================================================
    # PRIVATE HELPERS
    # ========================================================================
    
    def _hwm_key(
        self,
        user_id: str,
        strategy_id: Optional[str],
        asset: str,
    ) -> str:
        """Generate HWM lookup key."""
        strategy_part = strategy_id or "global"
        return f"{user_id}:{strategy_part}:{asset}"
    
    def _get_period(self) -> str:
        """Get current period string based on config."""
        now = datetime.utcnow()
        
        if self.config.high_water_mark_period == "daily":
            return now.strftime("%Y-%m-%d")
        elif self.config.high_water_mark_period == "weekly":
            return now.strftime("%Y-W%U")
        elif self.config.high_water_mark_period == "monthly":
            return now.strftime("%Y-%m")
        elif self.config.high_water_mark_period == "yearly":
            return now.strftime("%Y")
        else:
            return now.strftime("%Y-%m")
