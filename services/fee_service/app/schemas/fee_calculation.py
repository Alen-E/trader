"""Fee Calculation Schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class FeeCalculationRequest(BaseModel):
    """Request to calculate fees."""
    user_id: str = Field(..., description="User ID")
    realized_pnl: float = Field(..., description="Realized P&L")
    current_portfolio_value: float = Field(..., description="Current portfolio value")


class FeeCalculationResponse(BaseModel):
    """Fee calculation response."""
    user_id: str
    realized_pnl: float
    high_water_mark: float
    fee_pct: float
    fees_due: float
    new_hwm: float

    class Config:
        from_attributes = True


class FeeStatementResponse(BaseModel):
    """User fee statement."""
    user_id: str
    high_water_mark: float
    total_fees_accrued: float
    total_fees_collected: float
    last_reset: datetime
    created_at: datetime

    class Config:
        from_attributes = True
