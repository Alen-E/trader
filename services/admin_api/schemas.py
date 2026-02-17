"""Admin API schemas."""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class KillSwitchRequest(BaseModel):
    """Request to activate/deactivate kill switch."""

    action: str = Field(..., description="activate or deactivate")
    reason: Optional[str] = Field(None, description="Reason for action")
    force_close: bool = Field(False, description="Force close positions")


class StrategyStatusUpdate(BaseModel):
    """Request to update strategy status."""

    strategy_id: str = Field(..., description="Strategy ID")
    action: str = Field(..., description="enable or disable")
    reason: Optional[str] = Field(None, description="Reason for action")


class RiskLimitUpdate(BaseModel):
    """Request to update risk limits."""

    max_portfolio_size: Optional[float] = None
    max_position_size: Optional[float] = None
    max_daily_loss: Optional[float] = None
    max_drawdown_pct: Optional[float] = None
    symbol_limits: Optional[Dict[str, float]] = None


class ApprovalRequest(BaseModel):
    """Request approval for action."""

    approval_type: str = Field(..., description="Type of approval")
    description: str = Field(..., description="Description of action")
    metadata: Optional[Dict[str, Any]] = None


class CircuitBreakerReset(BaseModel):
    """Request to reset circuit breaker."""

    symbol: Optional[str] = None  # None = reset all
    reason: Optional[str] = None


class StatusResponse(BaseModel):
    """Status response."""

    status: str = "ok"
    message: str = ""
    data: Optional[Dict[str, Any]] = None
