"""Position state management."""

from dataclasses import dataclass, field
from typing import Dict, List
from datetime import datetime

from app.core.enums import PositionSide


@dataclass
class Position:
    """Single position."""

    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    realized_pnl: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)

    @property
    def notional_value(self) -> float:
        """Calculate notional value."""
        return self.quantity * self.entry_price

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": self.quantity,
            "entry_price": self.entry_price,
            "notional_value": self.notional_value,
            "realized_pnl": self.realized_pnl,
            "timestamp": self.timestamp.isoformat(),
        }


class PositionManager:
    """Manage open positions."""

    def __init__(self):
        """Initialize position manager."""
        self._positions: Dict[str, Position] = {}

    def open_position(
        self,
        symbol: str,
        side: PositionSide,
        quantity: float,
        entry_price: float,
    ) -> Position:
        """Open new position.

        Args:
            symbol: Trading symbol
            side: Position side
            quantity: Quantity
            entry_price: Entry price

        Returns:
            Position object
        """
        key = f"{symbol}_{side.value}"
        self._positions[key] = Position(
            symbol=symbol,
            side=side,
            quantity=quantity,
            entry_price=entry_price,
        )
        return self._positions[key]

    def close_position(self, symbol: str, side: PositionSide) -> None:
        """Close position.

        Args:
            symbol: Trading symbol
            side: Position side
        """
        key = f"{symbol}_{side.value}"
        if key not in self._positions:
            raise ValueError(f"Position not found: {key}")
        del self._positions[key]

    def get_position(self, symbol: str, side: PositionSide) -> Position:
        """Get position.

        Args:
            symbol: Trading symbol
            side: Position side

        Returns:
            Position or raises KeyError
        """
        key = f"{symbol}_{side.value}"
        return self._positions[key]

    def has_position(self, symbol: str, side: PositionSide) -> bool:
        """Check if position exists.

        Args:
            symbol: Trading symbol
            side: Position side

        Returns:
            True if position exists
        """
        key = f"{symbol}_{side.value}"
        return key in self._positions

    def get_all_positions(self) -> List[Position]:
        """Get all open positions.

        Returns:
            List of positions
        """
        return list(self._positions.values())

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "positions": [pos.to_dict() for pos in self._positions.values()],
            "total_positions": len(self._positions),
        }
