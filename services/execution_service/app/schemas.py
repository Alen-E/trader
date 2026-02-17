"""FastAPI request/response schemas with Pydantic v2 validation.

All monetary values use Decimal for precision.
All schemas include examples and detailed descriptions.
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from decimal import Decimal
from typing import Optional


class ExecutionRequest(BaseModel):
    """Execute trade request schema.
    
    Attributes:
        action: Trade action (BUY, SELL, or HOLD).
        candle: OHLCV candle data with at least 'close' price.
    """
    action: str = Field(
        ...,
        description="Trade action: BUY, SELL, or HOLD",
        pattern="^(BUY|SELL|HOLD)$"
    )
    candle: dict = Field(
        ...,
        description="OHLCV candle data",
        example={"close": 30000, "open": 29950, "high": 30100, "low": 29900}
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "action": "BUY",
                "candle": {"close": 30000}
            }
        }
    )
    
    @field_validator("action")
    @classmethod
    def validate_action(cls, v):
        """Ensure action is valid."""
        if v not in ("BUY", "SELL", "HOLD"):
            raise ValueError("Action must be BUY, SELL, or HOLD")
        return v
    
    @field_validator("candle")
    @classmethod
    def validate_candle(cls, v):
        """Ensure candle has required 'close' field."""
        if not isinstance(v, dict):
            raise ValueError("Candle must be a dictionary")
        if "close" not in v:
            raise ValueError("Candle must contain 'close' field")
        return v


class ExecutionResponse(BaseModel):
    """Execution result response schema.
    
    Attributes:
        order_id: Unique order ID or None for NOOP/rejected.
        side: BUY or SELL or None for NOOP/rejected.
        price: Execution price after slippage (Decimal).
        quantity: Number of units filled (Decimal).
        fee: Total fees charged (Decimal).
        slippage: Price impact amount (Decimal).
        status: FILLED, REJECTED, or NOOP.
        reason: Rejection reason if applicable.
        notional: Total notional value (Decimal).
    """
    order_id: Optional[str] = Field(
        None,
        description="Unique order identifier"
    )
    side: Optional[str] = Field(
        None,
        description="Trade side (BUY, SELL, or None)"
    )
    price: Decimal = Field(
        ...,
        description="Execution price after slippage",
        gt=0
    )
    quantity: Decimal = Field(
        ...,
        description="Quantity filled",
        ge=0
    )
    fee: Decimal = Field(
        ...,
        description="Total fees charged",
        ge=0
    )
    slippage: Decimal = Field(
        ...,
        description="Slippage amount",
        ge=0
    )
    status: str = Field(
        ...,
        description="Execution status",
        pattern="^(FILLED|REJECTED|NOOP)$"
    )
    reason: Optional[str] = Field(
        None,
        description="Rejection reason if applicable"
    )
    notional: Decimal = Field(
        ...,
        description="Total notional value",
        ge=0
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "order_id": "550e8400-e29b-41d4-a716-446655440000",
                "side": "BUY",
                "price": "30001.5",
                "quantity": "0.1",
                "fee": "1.20",
                "slippage": "1.5",
                "status": "FILLED",
                "reason": None,
                "notional": "3000.15"
            }
        }
    )
    
    @field_validator("price", "quantity", "fee", "slippage", "notional", mode="before")
    @classmethod
    def convert_to_decimal(cls, v):
        """Convert all monetary values to Decimal."""
        if isinstance(v, (int, float, str)):
            return Decimal(str(v))
        return v


class HealthResponse(BaseModel):
    """Health check response schema.
    
    Attributes:
        status: Service health status.
        service: Service name.
        version: Service version.
        balance: Current portfolio balance.
        positions: Number of open positions.
    """
    status: str = Field(..., description="Health status")
    service: str = Field(..., description="Service name")
    version: str = Field(default="1.0.0", description="Service version")
    balance: Optional[Decimal] = Field(None, description="Current balance")
    positions: Optional[int] = Field(None, description="Open positions")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "healthy",
                "service": "execution-service",
                "version": "1.0.0",
                "balance": "9998.80",
                "positions": 0
            }
        }
    )
