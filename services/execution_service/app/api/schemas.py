"""API schemas for execution service."""

from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import OrderType, OrderSide, OrderStatus, PositionSide


class OrderRequest(BaseModel):
    """Order submission request."""

    client_order_id: str = Field(..., min_length=1, max_length=255)
    symbol: str = Field(..., min_length=3, max_length=20)
    side: OrderSide
    order_type: OrderType
    quantity: float = Field(..., gt=0)
    price: Optional[float] = Field(None, ge=0)
    stop_price: Optional[float] = Field(None, ge=0)
    take_profit_price: Optional[float] = Field(None, ge=0)
    time_in_force: str = Field(default="GTC")  # GTC, IOC, FOK
    reduce_only: bool = False
    post_only: bool = False

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "client_order_id": "order-123",
                "symbol": "BTCUSDT",
                "side": "BUY",
                "order_type": "MARKET",
                "quantity": 0.1,
                "price": None,
                "time_in_force": "GTC",
            }
        }
    )


class OrderResponse(BaseModel):
    """Order response."""

    order_id: str
    client_order_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float]
    filled_qty: float
    avg_price: Optional[float]
    status: OrderStatus
    fees: float
    timestamp: datetime
    executed_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class FillResponse(BaseModel):
    """Order fill response."""

    order_id: str
    symbol: str
    side: OrderSide
    filled_qty: float
    avg_price: float
    fees: float
    status: OrderStatus

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "order_id": "uuid",
                "symbol": "BTCUSDT",
                "side": "BUY",
                "filled_qty": 0.1,
                "avg_price": 30015.0,
                "fees": 3.00,
                "status": "FILLED",
            }
        }
    )


class PositionResponse(BaseModel):
    """Position response."""

    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    current_price: float
    unrealized_pnl: float
    realized_pnl: float
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class BalanceResponse(BaseModel):
    """Account balance response."""

    balance: float
    equity: float
    used_margin: float
    free_margin: float
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class LedgerEntry(BaseModel):
    """Ledger entry."""

    order_id: str
    client_order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    fees: float
    pnl: Optional[float]
    timestamp: datetime
    status: OrderStatus

    model_config = ConfigDict(from_attributes=True)


class LedgerResponse(BaseModel):
    """Ledger response."""

    entries: List[LedgerEntry]
    total_trades: int
    total_fees: float
    total_pnl: float
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Error response."""

    error_code: str
    message: str
    context: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error_code": "ORDER_INVALID",
                "message": "Insufficient balance",
                "context": {"available": 1000, "required": 1500},
            }
        }
    )


class ExecutionResponse(BaseModel):
    """Execution response with order and fill details."""

    success: bool
    order: OrderResponse
    fill: Optional[FillResponse] = None
    message: str

    model_config = ConfigDict(from_attributes=True)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    service: str
    environment: str
    uptime_seconds: float
    timestamp: datetime
    mode: str  # PAPER or LIVE
