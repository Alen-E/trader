"""Dashboard Schemas - API response models."""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


# ========================================================================
# OVERVIEW SCHEMAS
# ========================================================================

class OverviewResponse(BaseModel):
    """Dashboard overview response."""
    total_balance: float = Field(..., description="Total wallet balance (USD)")
    available_balance: float = Field(..., description="Available for trading")
    unrealized_pnl: float = Field(..., description="Current unrealized PnL")
    realized_pnl: float = Field(..., description="Realized PnL (closed trades)")
    fees_paid: float = Field(..., description="Total performance fees")
    high_water_mark: float = Field(..., description="High water mark for fee calc")
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        schema_extra = {
            "example": {
                "total_balance": 50000.00,
                "available_balance": 45000.00,
                "unrealized_pnl": 2500.00,
                "realized_pnl": 1000.00,
                "fees_paid": 300.00,
                "high_water_mark": 50000.00,
                "last_updated": "2024-01-15T10:30:00Z"
            }
        }


# ========================================================================
# POSITION SCHEMAS
# ========================================================================

class PositionResponse(BaseModel):
    """Open trading position."""
    symbol: str = Field(..., description="Trading pair (BTC/USD)")
    side: str = Field(..., description="LONG or SHORT")
    size: float = Field(..., description="Position size")
    entry_price: float = Field(..., description="Entry price")
    current_price: float = Field(..., description="Current price")
    unrealized_pnl: float = Field(..., description="Unrealized PnL")
    unrealized_pnl_pct: float = Field(..., description="PnL percentage")
    strategy_id: str = Field(..., description="Strategy ID")
    risk_level: str = Field(..., description="LOW, MEDIUM, or HIGH")
    open_time: datetime = Field(..., description="When position was opened")
    
    class Config:
        schema_extra = {
            "example": {
                "symbol": "BTC/USD",
                "side": "LONG",
                "size": 0.5,
                "entry_price": 45000.00,
                "current_price": 46000.00,
                "unrealized_pnl": 500.00,
                "unrealized_pnl_pct": 2.22,
                "strategy_id": "strategy_001",
                "risk_level": "MEDIUM",
                "open_time": "2024-01-15T09:00:00Z"
            }
        }


class PositionsListResponse(BaseModel):
    """List of open positions."""
    positions: List[PositionResponse]
    total_unrealized_pnl: float
    total_positions: int


# ========================================================================
# STRATEGY PERFORMANCE SCHEMAS
# ========================================================================

class StrategyPerformanceResponse(BaseModel):
    """Strategy performance metrics."""
    strategy_id: str = Field(..., description="Strategy ID")
    name: str = Field(..., description="Strategy name")
    enabled: bool = Field(..., description="Is strategy enabled")
    allocation_percent: float = Field(..., description="Capital allocation %")
    total_pnl: float = Field(..., description="Total PnL")
    total_pnl_pct: float = Field(..., description="PnL percentage")
    win_rate: float = Field(..., description="Win rate %")
    sharpe_ratio: float = Field(..., description="Sharpe ratio")
    max_drawdown: float = Field(..., description="Max drawdown %")
    fees_paid: float = Field(..., description="Fees paid")
    ai_enabled: bool = Field(..., description="AI advisor enabled")
    trades_count: int = Field(..., description="Total trades")
    max_consecutive_losses: int = Field(..., description="Max consecutive losses")
    
    class Config:
        schema_extra = {
            "example": {
                "strategy_id": "strategy_001",
                "name": "Momentum Bot",
                "enabled": True,
                "allocation_percent": 50.0,
                "total_pnl": 5000.00,
                "total_pnl_pct": 10.0,
                "win_rate": 65.5,
                "sharpe_ratio": 1.8,
                "max_drawdown": -5.2,
                "fees_paid": 500.00,
                "ai_enabled": True,
                "trades_count": 50,
                "max_consecutive_losses": 3
            }
        }


class StrategiesPerformanceListResponse(BaseModel):
    """List of strategy performances."""
    strategies: List[StrategyPerformanceResponse]
    total_strategy_pnl: float
    portfolio_allocation_used: float


# ========================================================================
# TRADE HISTORY SCHEMAS
# ========================================================================

class TradeResponse(BaseModel):
    """Executed trade record."""
    trade_id: str = Field(..., description="Unique trade ID")
    symbol: str = Field(..., description="Trading pair")
    side: str = Field(..., description="BUY or SELL")
    entry_price: Optional[float] = Field(None, description="Entry price")
    exit_price: Optional[float] = Field(None, description="Exit price")
    size: float = Field(..., description="Trade size")
    pnl: float = Field(..., description="Realized PnL")
    pnl_pct: float = Field(..., description="PnL percentage")
    strategy_id: str = Field(..., description="Strategy that executed")
    timestamp: datetime = Field(..., description="Trade execution time")
    status: str = Field(..., description="OPEN, CLOSED, or PARTIAL")
    
    class Config:
        schema_extra = {
            "example": {
                "trade_id": "trade_12345",
                "symbol": "ETH/USD",
                "side": "BUY",
                "entry_price": 2500.00,
                "exit_price": 2550.00,
                "size": 1.0,
                "pnl": 50.00,
                "pnl_pct": 2.0,
                "strategy_id": "strategy_001",
                "timestamp": "2024-01-15T10:00:00Z",
                "status": "CLOSED"
            }
        }


class TradesHistoryResponse(BaseModel):
    """Trade history paginated response."""
    trades: List[TradeResponse]
    total_trades: int
    total_realized_pnl: float
    page: int
    page_size: int


# ========================================================================
# RISK METRICS SCHEMAS
# ========================================================================

class RiskMetricsResponse(BaseModel):
    """Risk management metrics."""
    daily_loss_used: float = Field(..., description="Daily loss used")
    daily_loss_limit: float = Field(..., description="Daily loss limit")
    daily_loss_remaining: float = Field(...)
    daily_loss_percent: float = Field(..., description="% of daily limit used")
    margin_usage: float = Field(..., description="Margin used %")
    margin_available: float = Field(..., description="Available margin %")
    leverage: float = Field(..., description="Current leverage")
    max_leverage: float = Field(..., description="Max allowed leverage")
    liquidation_price: Optional[float] = Field(None, description="Liquidation price")
    liquidation_buffer_percent: float = Field(..., description="Buffer % to liquidation")
    risk_level: str = Field(..., description="SAFE, WARNING, or CRITICAL")
    
    class Config:
        schema_extra = {
            "example": {
                "daily_loss_used": 2000.00,
                "daily_loss_limit": 5000.00,
                "daily_loss_remaining": 3000.00,
                "daily_loss_percent": 40.0,
                "margin_usage": 60.0,
                "margin_available": 40.0,
                "leverage": 2.0,
                "max_leverage": 3.0,
                "liquidation_price": 42000.00,
                "liquidation_buffer_percent": 15.0,
                "risk_level": "WARNING"
            }
        }


# ========================================================================
# STRATEGY CONTROL SCHEMAS
# ========================================================================

class StrategyToggleRequest(BaseModel):
    """Toggle strategy on/off."""
    enabled: bool = Field(..., description="Enable or disable")


class StrategyAllocationRequest(BaseModel):
    """Update capital allocation."""
    allocation_percent: float = Field(..., ge=0.0, le=100.0)


class StrategyRiskProfileRequest(BaseModel):
    """Update risk profile."""
    profile: str = Field(..., description="LOW, MEDIUM, or HIGH")


class StrategyAIToggleRequest(BaseModel):
    """Toggle AI advisor."""
    enabled: bool = Field(..., description="Enable or disable AI")


class StrategyControlResponse(BaseModel):
    """Response to strategy control action."""
    success: bool
    message: str
    strategy_id: str
    event_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
