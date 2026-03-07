"""
Canonical Order & Fill Models

Exchange-agnostic models that all exchanges normalize to.
No exchange-specific fields leak past these boundaries.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
import uuid


class OrderSide(str, Enum):
    """Order side."""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    """Order type."""
    LIMIT = "LIMIT"
    MARKET = "MARKET"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


class OrderStatus(str, Enum):
    """Order status."""
    PENDING = "PENDING"
    OPEN = "OPEN"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class TimeInForce(str, Enum):
    """Time in force."""
    GTC = "GTC"  # Good-til-cancelled
    IOC = "IOC"  # Immediate or cancel
    FOK = "FOK"  # Fill or kill
    GTX = "GTX"  # Good-til-expiry


@dataclass(frozen=True)
class CanonicalOrder:
    """
    Canonical order representation.
    
    All exchange orders map to this structure.
    Exchange-specific fields are NOT included.
    """
    
    # Core identifiers
    order_id: str  # Internal order ID (UUID or deterministic hash)
    exchange_order_id: str  # Exchange-assigned order ID
    exchange_name: str  # "binance", "bybit", etc.
    
    # Market info
    symbol: str  # "BTC/USD"
    side: OrderSide
    order_type: OrderType
    
    # Pricing
    price: Decimal  # Limit price, None for market
    quantity: Decimal  # Original order quantity
    filled_quantity: Decimal = Decimal("0")
    remaining_quantity: Decimal = None  # Calculated on deserialize
    average_fill_price: Decimal = Decimal("0")
    
    # User context (for auditing)
    user_id: str = ""
    strategy_id: Optional[str] = None
    
    # Order state
    status: OrderStatus = OrderStatus.PENDING
    time_in_force: TimeInForce = TimeInForce.GTC
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    filled_at: Optional[datetime] = None
    
    # Fees and slippage
    fee_paid: Decimal = Decimal("0")
    fee_asset: str = "USDT"
    
    def __post_init__(self):
        """Validate and compute derived fields."""
        assert self.quantity > 0, "Quantity must be positive"
        assert self.filled_quantity <= self.quantity, "Filled > quantity"
        assert self.price is None or self.price > 0, "Price must be positive"
        
        # Calculate remaining (not stored since frozen)
        if object.__getattribute__(self, 'remaining_quantity') is None:
            object.__setattr__(
                self,
                'remaining_quantity',
                self.quantity - self.filled_quantity
            )
    
    def notional(self) -> Decimal:
        """Total notional value at filled price."""
        return self.filled_quantity * self.average_fill_price
    
    def is_closed(self) -> bool:
        """True if order is fully filled, cancelled, or rejected."""
        return self.status in (
            OrderStatus.FILLED,
            OrderStatus.CANCELLED,
            OrderStatus.REJECTED,
            OrderStatus.EXPIRED,
        )


@dataclass(frozen=True)
class CanonicalFill:
    """
    Canonical fill (execution) representation.
    
    Represents a partial or complete execution.
    All exchange fills map to this.
    """
    
    # Core identifiers
    exchange_fill_id: str  # Exchange's trade/execution ID
    exchange_name: str  # "binance", "bybit", etc.
    
    # Order reference
    order_id: str  # Reference to CanonicalOrder
    exchange_order_id: str  # Exchange order ID
    
    # Execution details
    symbol: str
    side: OrderSide
    
    # Quantity filled
    filled_quantity: Decimal
    fill_price: Decimal  # Price at which this portion was filled
    
    # Fees
    fee_amount: Decimal = Decimal("0")
    fee_asset: str = "USDT"
    
    # User context
    user_id: str = ""
    
    # Timestamp
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Internal ID (generated)
    fill_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Idempotency
    is_duplicate: bool = False
    
    def notional(self) -> Decimal:
        """Total notional value of this fill."""
        return self.filled_quantity * self.fill_price


@dataclass(frozen=True)
class CanonicalPosition:
    """Canonical position representation (futures)."""
    
    position_id: str
    exchange_name: str
    symbol: str
    side: OrderSide  # LONG or SHORT
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal = Decimal("0")
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def notional(self) -> Decimal:
        """Total position notional."""
        return self.quantity * self.current_price
    
    def pnl_percent(self) -> Decimal:
        """Unrealized PnL as percentage."""
        if self.entry_price == 0:
            return Decimal("0")
        
        if self.side == OrderSide.BUY:
            return ((self.current_price - self.entry_price) / self.entry_price) * 100
        else:
            return ((self.entry_price - self.current_price) / self.entry_price) * 100


@dataclass(frozen=True)
class CanonicalBalance:
    """Canonical balance representation."""
    
    asset: str  # "BTC", "USD", etc.
    exchange_name: str
    total: Decimal
    available: Decimal
    locked: Decimal = Decimal("0")
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Validate balance consistency."""
        assert self.total >= 0, "Total must be non-negative"
        assert self.available >= 0, "Available must be non-negative"
        assert self.locked >= 0, "Locked must be non-negative"
        assert self.total == self.available + self.locked, \
            f"Balance mismatch: {self.total} != {self.available} + {self.locked}"
