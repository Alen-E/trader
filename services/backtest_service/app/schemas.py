"""API schemas with Pydantic v2 validation."""

from pydantic import BaseModel, Field, field_validator
from typing import List


class BacktestRequestSchema(BaseModel):
    """Backtest request schema."""
    
    symbol: str = Field(default="BTCUSDT", description="Trading symbol")
    initial_capital: float = Field(default=10000.0, description="Starting capital")
    start_index: int = Field(default=0, description="Start candle index")
    end_index: int = Field(default=1000, description="End candle index")
    
    @field_validator('initial_capital')
    @classmethod
    def validate_capital(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Capital must be positive")
        return v
    
    @field_validator('start_index', 'end_index')
    @classmethod
    def validate_indices(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Index must be non-negative")
        return v


class BacktestResponseSchema(BaseModel):
    """Backtest response schema."""
    
    total_return_pct: float = Field(description="Total return %")
    win_rate: float = Field(description="Win rate 0-1")
    average_win: float = Field(description="Average winning trade")
    average_loss: float = Field(description="Average losing trade")
    profit_factor: float = Field(description="Profit factor")
    max_drawdown_pct: float = Field(description="Max drawdown %")
    sharpe_ratio: float = Field(description="Sharpe ratio")
    total_trades: int = Field(description="Total trades")
    winning_trades: int = Field(description="Winning trades")
    losing_trades: int = Field(description="Losing trades")
    equity_curve: List[float] = Field(description="Equity curve")
    final_balance: float = Field(description="Final balance")


class HealthResponseSchema(BaseModel):
    """Health check response."""
    
    status: str
    service: str
    version: str
