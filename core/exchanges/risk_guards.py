"""
Risk Guards

Core risk management and capital safety checks.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Optional, Tuple, List

logger = logging.getLogger(__name__)


@dataclass
class RiskConfig:
    """Risk configuration."""
    
    # Account limits
    max_account_loss_percent: Decimal = Decimal("5")  # 5%
    max_daily_loss: Decimal = Decimal("10000")
    max_position_exposure: Decimal = Decimal("1000000")
    max_single_order: Decimal = Decimal("100000")
    
    # Per-trade limits
    max_risk_per_trade: Decimal = Decimal("2")  # 2% of account
    max_leverage: Decimal = Decimal("1")  # No leverage by default
    
    # Trading hours
    trading_enabled: bool = True
    trading_start_hour: int = 0
    trading_end_hour: int = 23
    
    # Whitelist/blacklist
    allowed_symbols: List[str] = field(default_factory=list)  # [] = all allowed
    blocked_symbols: List[str] = field(default_factory=list)
    
    # Exotic limits
    min_candle_close: Decimal = Decimal("0.01")  # Reject 0 closes
    max_slippage_bps: int = 100  # basis points
    
    def __post_init__(self):
        # Validate percentages
        assert Decimal("0") < self.max_account_loss_percent < Decimal("100")
        assert self.max_leverage >= Decimal("1")


class GuardResult:
    """Result of a guard check."""
    
    def __init__(self, passed: bool, reason: Optional[str] = None):
        self.passed = passed
        self.reason = reason
        self.timestamp = datetime.utcnow()
    
    def __str__(self):
        return f"GuardResult(passed={self.passed}, reason={self.reason})"


class RiskGuards:
    """Enforce risk management rules."""
    
    def __init__(self, config: RiskConfig):
        self.config = config
        self.account_balance = Decimal("100000")
        self.daily_loss = Decimal("0")
        self.open_positions: Dict[str, Decimal] = {}  # symbol -> notional
        self.trade_history: List[Dict] = []
        self.last_reset = datetime.utcnow()
    
    def set_account_balance(self, balance: Decimal) -> None:
        """Update account balance."""
        self.account_balance = balance
    
    def guard_trading_hours(self) -> GuardResult:
        """Check if trading is allowed at this hour."""
        if not self.config.trading_enabled:
            return GuardResult(False, "Trading is disabled")
        
        current_hour = datetime.utcnow().hour
        if not (self.config.trading_start_hour <= current_hour <= self.config.trading_end_hour):
            return GuardResult(
                False,
                f"Trading outside hours: {current_hour} not in "
                f"[{self.config.trading_start_hour}, {self.config.trading_end_hour}]"
            )
        
        return GuardResult(True)
    
    def guard_symbol(self, symbol: str) -> GuardResult:
        """Check if symbol is allowed for trading."""
        if self.config.allowed_symbols and symbol not in self.config.allowed_symbols:
            return GuardResult(False, f"Symbol not in whitelist: {symbol}")
        
        if symbol in self.config.blocked_symbols:
            return GuardResult(False, f"Symbol is blocked: {symbol}")
        
        return GuardResult(True)
    
    def guard_price(self, price: Decimal) -> GuardResult:
        """Validate price sanity."""
        if price <= self.config.min_candle_close:
            return GuardResult(False, f"Price too low: {price}")
        
        return GuardResult(True)
    
    def guard_order_size(self, quantity: Decimal, price: Decimal) -> GuardResult:
        """Check order size limits."""
        notional = quantity * price
        
        if notional > self.config.max_single_order:
            return GuardResult(
                False,
                f"Order size {notional} exceeds max {self.config.max_single_order}"
            )
        
        total_exposure = sum(self.open_positions.values()) + notional
        if total_exposure > self.config.max_position_exposure:
            return GuardResult(
                False,
                f"Total exposure {total_exposure} exceeds max "
                f"{self.config.max_position_exposure}"
            )
        
        return GuardResult(True)
    
    def guard_account_loss(self) -> GuardResult:
        """Check account loss limits."""
        # Daily loss
        if self.daily_loss > self.config.max_daily_loss:
            return GuardResult(
                False,
                f"Daily loss {self.daily_loss} exceeds limit {self.config.max_daily_loss}"
            )
        
        # Account loss percentage
        max_loss_amount = self.account_balance * (
            self.config.max_account_loss_percent / Decimal("100")
        )
        if self.daily_loss > max_loss_amount:
            return GuardResult(
                False,
                f"Loss percentage {self.daily_loss / self.account_balance * 100:.2f}% "
                f"exceeds max {self.config.max_account_loss_percent}%"
            )
        
        return GuardResult(True)
    
    def guard_risk_per_trade(
        self,
        quantity: Decimal,
        entry_price: Decimal,
        stop_loss: Optional[Decimal] = None,
    ) -> GuardResult:
        """Check risk-per-trade limits."""
        if not stop_loss:
            return GuardResult(True)  # No stop loss specified
        
        # Calculate risk
        risk_amount = quantity * abs(entry_price - stop_loss)
        risk_percent = (risk_amount / self.account_balance) * Decimal("100")
        
        max_risk = (
            self.account_balance *
            (self.config.max_risk_per_trade / Decimal("100"))
        )
        
        if risk_amount > max_risk:
            return GuardResult(
                False,
                f"Risk {risk_percent:.2f}% exceeds max {self.config.max_risk_per_trade}%"
            )
        
        return GuardResult(True)
    
    def guard_leverage(self, leverage: Decimal) -> GuardResult:
        """Check leverage limits."""
        if leverage > self.config.max_leverage:
            return GuardResult(
                False,
                f"Leverage {leverage} exceeds max {self.config.max_leverage}"
            )
        
        return GuardResult(True)
    
    def execute_guard_all(
        self,
        symbol: str,
        quantity: Decimal,
        price: Decimal,
        stop_loss: Optional[Decimal] = None,
    ) -> Tuple[bool, Optional[str]]:
        """
        Execute all guards.
        
        Returns:
            Tuple of (all_passed: bool, failure_reason: Optional[str])
        """
        guards = [
            ("Trading hours", self.guard_trading_hours()),
            ("Symbol allowed", self.guard_symbol(symbol)),
            ("Price valid", self.guard_price(price)),
            ("Order size", self.guard_order_size(quantity, price)),
            ("Account loss", self.guard_account_loss()),
            ("Risk per trade", self.guard_risk_per_trade(quantity, price, stop_loss)),
        ]
        
        for guard_name, result in guards:
            if not result.passed:
                logger.warning(f"Guard failed [{guard_name}]: {result.reason}")
                return False, result.reason
        
        logger.info(f"All guards passed for {symbol} {quantity}@{price}")
        return True, None
    
    def record_trade(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        pnl: Decimal,
    ) -> None:
        """Record a trade for history and loss tracking."""
        self.trade_history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "symbol": symbol,
            "side": side,
            "quantity": str(quantity),
            "price": str(price),
            "pnl": str(pnl),
        })
        
        if pnl < 0:
            self.daily_loss += abs(pnl)
    
    def reset_daily_limits(self) -> None:
        """Reset daily loss counter (call at end of trade day)."""
        now = datetime.utcnow()
        if (now - self.last_reset).days >= 1:
            logger.info(f"Resetting daily limits. Daily loss was: {self.daily_loss}")
            self.daily_loss = Decimal("0")
            self.last_reset = now
    
    def get_status(self) -> Dict:
        """Get risk status."""
        return {
            "account_balance": str(self.account_balance),
            "daily_loss": str(self.daily_loss),
            "daily_loss_percent": str(
                (self.daily_loss / self.account_balance * 100)
                if self.account_balance > 0 else 0
            ),
            "position_exposure": str(sum(self.open_positions.values())),
            "trade_count": len(self.trade_history),
            "trading_enabled": self.config.trading_enabled,
        }
