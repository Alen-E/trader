"""Execution service configuration with Pydantic v2.

All monetary values use Decimal for precision.
All parameters can be overridden via environment variables.
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from decimal import Decimal
from typing import Optional


class ExecutionConfig(BaseModel):
    """Configuration for the Execution Engine.
    
    Attributes:
        starting_balance: Initial portfolio balance in USD.
        taker_fee_rate: Trading fee rate as decimal (0.0004 = 0.04%).
        slippage_bps: Slippage in basis points (5 = 0.05%).
        max_risk_per_trade: Maximum risk per trade as % of balance (0.01 = 1%).
        max_drawdown: Maximum allowed drawdown (0.25 = 25%).
        max_open_positions: Maximum concurrent open positions.
        allow_short: Whether to allow short selling.
        order_id_deterministic: Use deterministic order IDs instead of UUID.
    """
    
    starting_balance: Decimal = Field(
        default=Decimal("10000"),
        description="Starting portfolio balance"
    )
    taker_fee_rate: Decimal = Field(
        default=Decimal("0.0004"),
        description="Exchange fee rate (0.0004 = 0.04%)"
    )
    slippage_bps: Decimal = Field(
        default=Decimal("5"),
        description="Slippage in basis points"
    )
    max_risk_per_trade: Decimal = Field(
        default=Decimal("0.01"),
        description="Max risk per trade as % of balance"
    )
    max_drawdown: Decimal = Field(
        default=Decimal("0.25"),
        description="Maximum allowed drawdown"
    )
    max_open_positions: int = Field(
        default=1,
        ge=1,
        description="Maximum concurrent positions"
    )
    allow_short: bool = Field(
        default=True,
        description="Allow short selling"
    )
    order_id_deterministic: bool = Field(
        default=True,
        description="Use deterministic order IDs"
    )
    
    model_config = ConfigDict(
        env_prefix="EXEC_",
        env_file=".env",
        json_schema_extra={
            "example": {
                "starting_balance": "10000",
                "taker_fee_rate": "0.0004",
                "slippage_bps": "5",
                "max_risk_per_trade": "0.01",
                "max_drawdown": "0.25",
                "max_open_positions": 1,
                "allow_short": True,
                "order_id_deterministic": True
            }
        }
    )
    
    @field_validator("starting_balance", "taker_fee_rate", "slippage_bps", 
                     "max_risk_per_trade", "max_drawdown", mode="before")
    @classmethod
    def validate_positive(cls, v):
        """Ensure all monetary values are positive."""
        val = Decimal(str(v)) if not isinstance(v, Decimal) else v
        if val <= 0:
            raise ValueError("Value must be positive")
        return val
    
    @field_validator("max_drawdown", mode="after")
    @classmethod
    def validate_drawdown(cls, v):
        """Ensure max drawdown is between 0 and 1."""
        if not (0 < v < 1):
            raise ValueError("Max drawdown must be between 0 and 1")
        return v
