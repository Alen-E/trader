"""Real-time risk enforcement."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Optional, Tuple

from .portfolio_limits import PortfolioLimits
from observability.logging import get_logger


logger = get_logger(__name__)


@dataclass
class RiskMetrics:
    """Real-time risk metrics."""

    portfolio_value: Decimal = Decimal("0")
    cash_balance: Decimal = Decimal("0")
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    drawdown_pct: float = 0.0
    open_positions: int = 0
    daily_trades: int = 0
    daily_loss: Decimal = Decimal("0")
    max_hourly_loss: Decimal = Decimal("0")


class RealTimeRiskEnforcer:
    """Enforces risk limits in real-time."""

    def __init__(self, limits: PortfolioLimits):
        """Initialize risk enforcer.

        Args:
            limits: PortfolioLimits instance.
        """
        self.limits = limits
        self.metrics = RiskMetrics()
        self.position_values: Dict[str, Decimal] = {}
        self.last_reset = datetime.utcnow()

    def update_metrics(
        self,
        portfolio_value: Decimal,
        cash_balance: Decimal,
        unrealized_pnl: Decimal,
        realized_pnl: Decimal,
        drawdown_pct: float,
        open_positions: int,
    ) -> None:
        """Update risk metrics.

        Args:
            portfolio_value: Total portfolio value.
            cash_balance: Available cash.
            unrealized_pnl: Unrealized profit/loss.
            realized_pnl: Realized profit/loss.
            drawdown_pct: Current drawdown percentage.
            open_positions: Number of open positions.
        """
        self.metrics.portfolio_value = portfolio_value
        self.metrics.cash_balance = cash_balance
        self.metrics.unrealized_pnl = unrealized_pnl
        self.metrics.realized_pnl = realized_pnl
        self.metrics.drawdown_pct = drawdown_pct
        self.metrics.open_positions = open_positions

    def record_trade(self, symbol: str, notional: Decimal) -> None:
        """Record a trade.

        Args:
            symbol: Trading symbol.
            notional: Trade notional value.
        """
        self.metrics.daily_trades += 1
        self._reset_if_day_changed()

    def record_loss(self, loss: Decimal) -> None:
        """Record a loss.

        Args:
            loss: Loss amount.
        """
        self.metrics.daily_loss += loss
        self._reset_if_day_changed()

    def update_position(self, symbol: str, notional: Decimal) -> None:
        """Update position value.

        Args:
            symbol: Trading symbol.
            notional: Position notional value.
        """
        self.position_values[symbol] = notional

    def _reset_if_day_changed(self) -> None:
        """Reset daily metrics if day has changed."""
        now = datetime.utcnow()
        if (now - self.last_reset).days >= 1:
            self.metrics.daily_trades = 0
            self.metrics.daily_loss = Decimal("0")
            self.last_reset = now

    def can_trade(self, symbol: str, notional: Decimal) -> Tuple[bool, str]:
        """Check if trade is allowed.

        Args:
            symbol: Trading symbol.
            notional: Trade notional value.

        Returns:
            Tuple of (is_allowed, reason).
        """
        # Check portfolio size
        if self.metrics.portfolio_value + notional > self.limits.max_portfolio_size:
            return False, "Would exceed max portfolio size"

        # Check position size
        is_valid, reason = self.limits.validate_position(symbol, notional)
        if not is_valid:
            return False, reason

        # Check drawdown limit
        if self.metrics.drawdown_pct >= self.limits.max_drawdown_pct:
            return False, "Max drawdown limit reached"

        # Check daily loss
        if self.metrics.daily_loss >= self.limits.max_daily_loss:
            return False, "Max daily loss limit reached"

        # Check daily trades
        if self.metrics.daily_trades >= self.limits.max_daily_trades:
            return False, "Max daily trades limit reached"

        # Check open positions
        if self.metrics.open_positions >= self.limits.max_open_positions:
            return False, "Max open positions limit reached"

        # Check cash availability
        if self.metrics.cash_balance < notional:
            return False, "Insufficient cash balance"

        return True, "OK"

    def get_status(self) -> dict:
        """Get risk status.

        Returns:
            Status dictionary.
        """
        return {
            "metrics": {
                "portfolio_value": float(self.metrics.portfolio_value),
                "cash_balance": float(self.metrics.cash_balance),
                "unrealized_pnl": float(self.metrics.unrealized_pnl),
                "realized_pnl": float(self.metrics.realized_pnl),
                "drawdown_pct": self.metrics.drawdown_pct,
                "open_positions": self.metrics.open_positions,
                "daily_trades": self.metrics.daily_trades,
                "daily_loss": float(self.metrics.daily_loss),
            },
            "limits": self.limits.to_dict(),
            "utilization": {
                "portfolio": float(
                    self.metrics.portfolio_value / self.limits.max_portfolio_size * 100
                ),
                "daily_loss": float(
                    self.metrics.daily_loss / self.limits.max_daily_loss * 100
                ),
                "daily_trades": float(
                    self.metrics.daily_trades / self.limits.max_daily_trades * 100
                ),
                "positions": float(
                    self.metrics.open_positions / self.limits.max_open_positions * 100
                ),
            },
        }
