"""
Execution Features Schema - Order execution and fill tracking.
Defines structures for orders, fills, executions, and execution quality metrics.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class OrderSide(str, Enum):
    """Order direction."""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order type."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TRAILING_STOP = "trailing_stop"


class OrderStatus(str, Enum):
    """Order status."""
    PENDING = "pending"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class OrderFill:
    """Individual order fill/execution."""
    
    fill_id: str
    quantity: int
    price: float
    timestamp: datetime
    
    # Fill cost
    fill_cost: float = field(init=False)
    
    def __post_init__(self):
        """Calculate derived fields."""
        self.fill_cost = self.quantity * self.price
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "fill_id": self.fill_id,
            "quantity": self.quantity,
            "price": self.price,
            "timestamp": self.timestamp.isoformat(),
            "fill_cost": self.fill_cost,
        }


@dataclass
class Order:
    """Trading order."""
    
    order_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: int
    price: float  # Limit price or stop price
    
    # Fill tracking
    filled_quantity: int = 0
    remaining_quantity: int = field(init=False)
    average_fill_price: float = 0.0
    fills: List[OrderFill] = field(default_factory=list)
    
    # Order status
    status: OrderStatus = OrderStatus.PENDING
    
    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    
    # Cost tracking
    total_fill_cost: float = field(init=False)
    commission: float = 0.0
    total_cost_including_commission: float = field(init=False)
    
    def __post_init__(self):
        """Calculate derived fields."""
        self.remaining_quantity = self.quantity - self.filled_quantity
        self.total_fill_cost = sum(f.fill_cost for f in self.fills)
        self.total_cost_including_commission = self.total_fill_cost + self.commission
        
        if self.filled_quantity > 0:
            self.average_fill_price = self.total_fill_cost / self.filled_quantity
    
    def add_fill(self, fill: OrderFill) -> None:
        """Add a fill to the order."""
        self.fills.append(fill)
        self.filled_quantity += fill.quantity
        self.remaining_quantity -= fill.quantity
        
        if self.remaining_quantity == 0:
            self.status = OrderStatus.FILLED
            self.filled_at = fill.timestamp
        elif self.filled_quantity > 0:
            self.status = OrderStatus.PARTIALLY_FILLED
        
        # Update average fill price
        if self.filled_quantity > 0:
            self.total_fill_cost = sum(f.fill_cost for f in self.fills)
            self.average_fill_price = self.total_fill_cost / self.filled_quantity
    
    def cancel(self) -> None:
        """Cancel the order."""
        self.status = OrderStatus.CANCELLED
        self.cancelled_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "quantity": self.quantity,
            "price": self.price,
            "filled_quantity": self.filled_quantity,
            "remaining_quantity": self.remaining_quantity,
            "average_fill_price": self.average_fill_price,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "filled_at": self.filled_at.isoformat() if self.filled_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "fills": [f.to_dict() for f in self.fills],
            "total_cost_including_commission": self.total_cost_including_commission,
            "commission": self.commission,
        }


@dataclass
class ExecutionMetrics:
    """Order execution quality metrics."""
    
    # Execution price quality
    slippage_bps: float  # Basis points vs decision price
    execution_price_vs_vwap: float  # Execution price vs volume-weighted avg
    execution_price_vs_twap: float  # Execution price vs time-weighted avg
    
    # Execution timing
    time_to_fill: float  # Seconds from order to fill
    fill_rate: float  # Percentage of order filled
    
    # Cost metrics
    total_commission: float
    execution_cost_bps: float  # Total cost in basis points
    
    # Market impact
    market_impact_bps: float  # Estimated market impact
    implementation_shortfall: float  # Total execution cost
    
    # Fill quality
    number_of_fills: int
    average_fill_size: float
    largest_fill_size: float
    fill_consistency: float  # Standard deviation of fill sizes
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "slippage_bps": self.slippage_bps,
            "execution_price_vs_vwap": self.execution_price_vs_vwap,
            "execution_price_vs_twap": self.execution_price_vs_twap,
            "time_to_fill": self.time_to_fill,
            "fill_rate": self.fill_rate,
            "total_commission": self.total_commission,
            "execution_cost_bps": self.execution_cost_bps,
            "market_impact_bps": self.market_impact_bps,
            "implementation_shortfall": self.implementation_shortfall,
            "number_of_fills": self.number_of_fills,
            "average_fill_size": self.average_fill_size,
            "largest_fill_size": self.largest_fill_size,
            "fill_consistency": self.fill_consistency,
        }


@dataclass
class Execution:
    """Complete trade execution."""
    
    order: Order
    execution_metrics: ExecutionMetrics
    
    # Realized P&L
    entry_price: float
    exit_price: float
    quantity: int
    realized_pnl: float = field(init=False)
    realized_pnl_pct: float = field(init=False)
    
    # Strategy context
    strategy: str = "unknown"
    signal_strength: float = 1.0
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Calculate P&L."""
        if self.order.side == OrderSide.BUY:
            self.realized_pnl = (self.exit_price - self.entry_price) * self.quantity
        else:  # SELL
            self.realized_pnl = (self.entry_price - self.exit_price) * self.quantity
        
        self.realized_pnl_pct = (self.realized_pnl / (self.entry_price * self.quantity)) if self.entry_price * self.quantity != 0 else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "order": self.order.to_dict(),
            "execution_metrics": self.execution_metrics.to_dict(),
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "quantity": self.quantity,
            "realized_pnl": self.realized_pnl,
            "realized_pnl_pct": self.realized_pnl_pct,
            "strategy": self.strategy,
            "signal_strength": self.signal_strength,
            "timestamp": self.timestamp.isoformat(),
        }
