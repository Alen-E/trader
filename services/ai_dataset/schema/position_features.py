"""
Position Features Schema - Portfolio and position tracking metrics.
Defines structures for position state, holdings, and P&L tracking.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class PositionSide(str, Enum):
    """Position direction."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


@dataclass
class Position:
    """Individual security position."""
    
    symbol: str
    quantity: int
    entry_price: float
    current_price: float
    side: PositionSide
    
    # Profit/Loss
    unrealized_pnl: float = field(init=False)
    unrealized_pnl_pct: float = field(init=False)
    
    # Position sizing
    notional_value: float = field(init=False)
    position_weight: float = 0.0
    
    # Risk metrics
    cost_basis: float = field(init=False)
    open_date: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Calculate derived fields."""
        if self.side == PositionSide.LONG:
            self.unrealized_pnl = (self.current_price - self.entry_price) * self.quantity
        elif self.side == PositionSide.SHORT:
            self.unrealized_pnl = (self.entry_price - self.current_price) * self.quantity
        else:
            self.unrealized_pnl = 0.0
        
        self.unrealized_pnl_pct = (self.unrealized_pnl / (self.entry_price * self.quantity)) if self.entry_price * self.quantity != 0 else 0.0
        self.notional_value = abs(self.current_price * self.quantity)
        self.cost_basis = self.entry_price * self.quantity
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "symbol": self.symbol,
            "quantity": self.quantity,
            "entry_price": self.entry_price,
            "current_price": self.current_price,
            "side": self.side.value,
            "unrealized_pnl": self.unrealized_pnl,
            "unrealized_pnl_pct": self.unrealized_pnl_pct,
            "notional_value": self.notional_value,
            "position_weight": self.position_weight,
            "cost_basis": self.cost_basis,
            "open_date": self.open_date.isoformat(),
        }


@dataclass
class PortfolioState:
    """Complete portfolio state snapshot."""
    
    # Portfolio totals
    total_notional_value: float
    total_cash: float
    total_equity: float
    
    # Position tracking
    positions: List[Position] = field(default_factory=list)
    num_positions: int = field(init=False)
    max_position_size: float = field(init=False)
    
    # P&L tracking
    realized_pnl: float = 0.0
    unrealized_pnl: float = field(init=False)
    total_pnl: float = field(init=False)
    total_pnl_pct: float = field(init=False)
    
    # Diversification
    position_concentration: float = field(init=False)
    sector_concentration: float = field(init=False)
    num_long_positions: int = field(init=False)
    num_short_positions: int = field(init=False)
    
    # Returns
    date_return: float = 0.0
    ytd_return: float = 0.0
    total_return: float = 0.0
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Calculate derived fields."""
        self.num_positions = len(self.positions)
        self.unrealized_pnl = sum(p.unrealized_pnl for p in self.positions)
        self.total_pnl = self.realized_pnl + self.unrealized_pnl
        
        total_invested = sum(p.cost_basis for p in self.positions)
        self.total_pnl_pct = (self.total_pnl / total_invested) if total_invested != 0 else 0.0
        
        max_weight = max(p.position_weight for p in self.positions) if self.positions else 0.0
        self.position_concentration = max_weight
        
        self.num_long_positions = sum(1 for p in self.positions if p.side == PositionSide.LONG)
        self.num_short_positions = sum(1 for p in self.positions if p.side == PositionSide.SHORT)
        
        total_notional = sum(p.notional_value for p in self.positions)
        if total_notional > 0:
            for position in self.positions:
                position.position_weight = position.notional_value / total_notional
        
        self.max_position_size = max(p.notional_value for p in self.positions) if self.positions else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_notional_value": self.total_notional_value,
            "total_cash": self.total_cash,
            "total_equity": self.total_equity,
            "num_positions": self.num_positions,
            "max_position_size": self.max_position_size,
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": self.unrealized_pnl,
            "total_pnl": self.total_pnl,
            "total_pnl_pct": self.total_pnl_pct,
            "position_concentration": self.position_concentration,
            "num_long_positions": self.num_long_positions,
            "num_short_positions": self.num_short_positions,
            "date_return": self.date_return,
            "ytd_return": self.ytd_return,
            "total_return": self.total_return,
            "positions": [p.to_dict() for p in self.positions],
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class PositionUpdate:
    """Position state change event."""
    
    position: Position
    change_type: str  # 'open', 'adjust', 'close', 'partial_close'
    quantity_changed: int
    price_at_change: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "position": self.position.to_dict(),
            "change_type": self.change_type,
            "quantity_changed": self.quantity_changed,
            "price_at_change": self.price_at_change,
            "timestamp": self.timestamp.isoformat(),
        }
