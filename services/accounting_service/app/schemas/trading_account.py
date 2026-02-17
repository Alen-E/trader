"""Trading Account Schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AllocateFundsRequest(BaseModel):
    """Request to allocate funds to trading account."""
    user_id: str = Field(..., description="User ID")
    amount: float = Field(..., gt=0, description="Amount to allocate")
    max_loss: Optional[float] = Field(None, description="Maximum allowed loss")


class ReleaseFundsRequest(BaseModel):
    """Request to release funds from trading account."""
    user_id: str = Field(..., description="User ID")
    amount: float = Field(..., gt=0, description="Amount to release")


class TradingAccountResponse(BaseModel):
    """Trading account response."""
    id: str
    user_id: str
    wallet_balance: float
    trading_balance: float
    allocated_amount: float
    max_trading_loss: Optional[float]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
