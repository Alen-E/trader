"""Domain models for the execution service.

All models use Decimal for monetary values and are fully typed.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Optional
from datetime import datetime


class OrderStatus(str, Enum):
    """Order execution status."""
    FILLED = "FILLED"
    REJECTED = "REJECTED"
    NOOP = "NOOP"


class Side(str, Enum):
    """Trade side."""
    BUY = "BUY"
    SELL = "SELL"


@dataclass(frozen=True)
class Order:
    """Immutable order execution record.
    
    Attributes:
        order_id: Unique order identifier (UUID5 or hash-based).
        side: BUY or SELL (None for NOOP).
        price: Execution price after slippage (Decimal).
        quantity: Number of units filled (Decimal).
        fee: Total fees charged (Decimal).
        slippage: Price impact in absolute terms (Decimal).
        status: FILLED, REJECTED, or NOOP.
        reason: Rejection reason if applicable.
        timestamp: UTC timestamp of execution.
        notional: Total notional value before fees (Decimal).
        fill_id: Unique fill identifier for idempotency.
        exchange_trade_id: Exchange-assigned trade ID.
        is_duplicate: True if this fill was a duplicate (ignored).
    """
    order_id: Optional[str]
    side: Optional[Side]
    price: Decimal
    quantity: Decimal
    fee: Decimal
    slippage: Decimal
    status: OrderStatus
    reason: Optional[str] = None
    timestamp: Optional[datetime] = None
    notional: Decimal = Decimal("0")
    fill_id: Optional[str] = None
    exchange_trade_id: Optional[str] = None
    is_duplicate: bool = False


@dataclass(frozen=True)
class FillEvent:
    """Immutable fill event from exchange or broker.
    
    Represents a fill notification that may arrive multiple times (duplicates).
    
    Attributes:
        order_id: The order being filled.
        fill_id: Unique fill identifier.
        exchange_trade_id: Exchange-assigned trade ID.
        filled_quantity: Quantity filled (Decimal).
        filled_price: Price at which filled (Decimal).
        timestamp: UTC timestamp of fill.
        notional_value: Total notional (quantity * price) before fees.
    """
    order_id: str
    fill_id: str
    exchange_trade_id: str
    filled_quantity: Decimal
    filled_price: Decimal
    timestamp: datetime
    notional_value: Decimal = Decimal("0")


@dataclass
class Position:
    """Open trading position.
    
    Attributes:
        position_id: Unique position identifier.
        side: BUY (long) or SELL (short).
        entry_price: Average entry price (Decimal).
        quantity: Number of units (Decimal).
        notional: Total notional value (Decimal).
        entry_fee: Fee paid to enter the position (Decimal).
        unrealized_pnl: Unrealized profit/loss (Decimal).
        created_at: UTC timestamp of position opening.
        last_updated: UTC timestamp of last update.
    """
    position_id: str
    side: Side
    entry_price: Decimal
    quantity: Decimal
    notional: Decimal
    entry_fee: Decimal = Decimal("0")
    unrealized_pnl: Decimal = Decimal("0")
    created_at: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    
    def update_pnl(self, current_price: Decimal) -> None:
        """Update unrealized PnL based on current price.
        
        Args:
            current_price: Current market price (Decimal).
        """
        if self.side == Side.BUY:
            self.unrealized_pnl = (current_price - self.entry_price) * self.quantity
        else:  # SELL
            self.unrealized_pnl = (self.entry_price - current_price) * self.quantity


