"""
Phase 8: Deterministic State Model.

Frozen, immutable trading state - the source of truth for all trades.
No timestamps, no randomness, pure function of ordered events.
"""

from dataclasses import dataclass
from typing import Dict, FrozenSet


@dataclass(frozen=True)
class TradingState:
    """
    Frozen (immutable) representation of trading state.
    
    All updates must use dataclasses.replace() to create new instances.
    No side effects, no timestamps, no randomness.
    
    Attributes:
        balances: Dict[str, float] - symbol -> balance mapping
        positions: Dict[str, float] - symbol -> position size mapping
        open_orders: Dict[str, dict] - order_id -> order details mapping
        realized_pnl: float - cumulative realized P&L
        sequence: int - monotonically incrementing event counter
        has_kill_switch: bool - whether kill switch is active
    """
    
    balances: Dict[str, float]
    positions: Dict[str, float]
    open_orders: Dict[str, dict]
    realized_pnl: float
    sequence: int
    has_kill_switch: bool = False

    def __post_init__(self) -> None:
        """Validate state invariants."""
        if not isinstance(self.balances, dict):
            raise RuntimeError("balances must be a dict")
        if not isinstance(self.positions, dict):
            raise RuntimeError("positions must be a dict")
        if not isinstance(self.open_orders, dict):
            raise RuntimeError("open_orders must be a dict")
        if not isinstance(self.realized_pnl, (int, float)):
            raise RuntimeError("realized_pnl must be numeric")
        if not isinstance(self.sequence, int):
            raise RuntimeError("sequence must be an int")
        if self.sequence < 0:
            raise RuntimeError("sequence must be non-negative")

    @classmethod
    def genesis(cls) -> "TradingState":
        """
        Create initial genesis state.
        
        Returns:
            TradingState: Initial state with empty balances/positions.
        """
        return cls(
            balances={},
            positions={},
            open_orders={},
            realized_pnl=0.0,
            sequence=0,
        )

    def to_dict(self) -> Dict:
        """
        Convert state to dict for serialization/hashing.
        
        Returns:
            Dict: State as dict suitable for JSON serialization.
        """
        return {
            "balances": self.balances,
            "positions": self.positions,
            "open_orders": self.open_orders,
            "realized_pnl": self.realized_pnl,
            "sequence": self.sequence,
        }

    def get_equity(self) -> float:
        """
        Calculate total equity (sum of all balances).
        
        Returns:
            float: Total equity across all assets.
        """
        return sum(self.balances.values())

    def get_balance(self, symbol: str) -> float:
        """
        Get balance for specific symbol.
        
        Args:
            symbol: Asset symbol
            
        Returns:
            float: Balance for symbol (0 if not held).
        """
        return self.balances.get(symbol, 0.0)

    def get_position(self, symbol: str) -> float:
        """
        Get position for specific symbol.
        
        Args:
            symbol: Asset symbol
            
        Returns:
            float: Position size (0 if no position).
        """
        return self.positions.get(symbol, 0.0)

    def get_open_order(self, order_id: str) -> dict:
        """
        Get open order details.
        
        Args:
            order_id: Order identifier
            
        Returns:
            dict: Order details or empty dict if not found.
        """
        return self.open_orders.get(order_id, {})

    def has_open_orders(self) -> bool:
        """
        Check if any open orders exist.
        
        Returns:
            bool: True if open_orders is non-empty.
        """
        return len(self.open_orders) > 0

    def open_order_ids(self) -> FrozenSet[str]:
        """
        Get frozen set of all open order IDs.
        
        Returns:
            FrozenSet[str]: Set of order IDs.
        """
        return frozenset(self.open_orders.keys())
