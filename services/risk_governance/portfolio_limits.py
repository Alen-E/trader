"""Portfolio-level risk limits enforcement."""

from dataclasses import dataclass, field
from typing import Dict, Optional
from decimal import Decimal


@dataclass
class PortfolioLimits:
    """Portfolio risk limits."""

    max_portfolio_size: Decimal = Decimal("1000000")  # Max notional
    max_leverage: Decimal = Decimal("1")  # No leverage for spot
    max_drawdown_pct: float = 20.0
    max_position_size: Decimal = Decimal("100000")  # Per symbol
    max_daily_loss: Decimal = Decimal("50000")
    max_daily_trades: int = 100
    max_open_positions: int = 10

    # Per-symbol limits
    symbol_limits: Dict[str, Decimal] = field(default_factory=dict)

    def set_symbol_limit(self, symbol: str, limit: Decimal) -> None:
        """Set limit for specific symbol.

        Args:
            symbol: Trading symbol.
            limit: Maximum notional exposure.
        """
        self.symbol_limits[symbol] = limit

    def get_symbol_limit(self, symbol: str) -> Decimal:
        """Get limit for specific symbol.

        Args:
            symbol: Trading symbol.

        Returns:
            Maximum notional exposure.
        """
        return self.symbol_limits.get(symbol, self.max_position_size)

    def validate_position(self, symbol: str, notional: Decimal) -> tuple:
        """Validate if position is within limits.

        Args:
            symbol: Trading symbol.
            notional: Position notional value.

        Returns:
            Tuple of (is_valid, reason).
        """
        limit = self.get_symbol_limit(symbol)

        if notional > limit:
            return False, f"Position {notional} exceeds symbol limit {limit}"

        if notional > self.max_position_size:
            return False, f"Position {notional} exceeds max position size {self.max_position_size}"

        return True, "OK"

    def to_dict(self) -> dict:
        """Convert to dictionary.

        Returns:
            Dictionary representation.
        """
        return {
            "max_portfolio_size": float(self.max_portfolio_size),
            "max_leverage": float(self.max_leverage),
            "max_drawdown_pct": self.max_drawdown_pct,
            "max_position_size": float(self.max_position_size),
            "max_daily_loss": float(self.max_daily_loss),
            "max_daily_trades": self.max_daily_trades,
            "max_open_positions": self.max_open_positions,
            "symbol_limits": {
                k: float(v) for k, v in self.symbol_limits.items()
            },
        }
