"""Domain models for backtest service."""

from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from enum import Enum
from typing import Optional


class TradeType(str, Enum):
    """Trade types."""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class Trade:
    """Executed trade record."""
    
    trade_id: str
    timestamp: datetime
    trade_type: TradeType
    entry_price: Decimal
    quantity: Decimal
    notional: Decimal
    fee: Decimal
    slippage: Decimal
    exit_price: Optional[Decimal] = None
    exit_time: Optional[datetime] = None
    pnl: Optional[Decimal] = None


@dataclass
class PortfolioState:
    """Portfolio state snapshot."""
    
    timestamp: datetime
    cash: Decimal
    position_quantity: Decimal
    position_entry_price: Optional[Decimal]
    equity: Decimal
    peak_equity: Decimal
    drawdown: Decimal


@dataclass
class EquityRecord:
    """Equity curve record."""
    
    timestamp: datetime
    equity: Decimal
    cash: Decimal
    asset_value: Decimal
    open_positions: int
