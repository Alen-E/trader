"""Configuration for backtest service."""

from pydantic import BaseModel, Field, field_validator
from decimal import Decimal


class BacktestConfig(BaseModel):
    """Backtest service configuration."""
    
    model_config = {"from_attributes": True}
    
    symbol: str = Field(default="BTCUSDT", description="Trading symbol")
    initial_capital: Decimal = Field(default=Decimal("10000"), description="Starting capital")
    start_index: int = Field(default=0, description="Start candle index")
    end_index: int = Field(default=1000, description="End candle index")
    max_slippage_bps: int = Field(default=5, description="Max slippage in basis points")
    taker_fee_rate: Decimal = Field(default=Decimal("0.0004"), description="Taker fee rate")
    max_drawdown_pct: Decimal = Field(default=Decimal("0.25"), description="Max drawdown threshold")
    position_size_pct: Decimal = Field(default=Decimal("0.95"), description="Position sizing as % of capital")
    
    @field_validator('initial_capital')
    @classmethod
    def validate_capital(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Initial capital must be positive")
        return v
    
    @field_validator('start_index', 'end_index')
    @classmethod
    def validate_indices(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Indices must be non-negative")
        return v
    
    @field_validator('max_drawdown_pct')
    @classmethod
    def validate_drawdown(cls, v: Decimal) -> Decimal:
        if v <= 0 or v > 1:
            raise ValueError("Max drawdown must be between 0 and 1")
        return v
    
    @field_validator('position_size_pct')
    @classmethod
    def validate_position_size(cls, v: Decimal) -> Decimal:
        if v <= 0 or v > 1:
            raise ValueError("Position size must be between 0 and 1")
        return v


class BacktestRequest(BaseModel):
    """API request for backtesting."""
    
    symbol: str = Field(default="BTCUSDT", description="Trading symbol")
    initial_capital: float = Field(default=10000, description="Starting capital")
    start_index: int = Field(default=0, description="Start candle index")
    end_index: int = Field(default=1000, description="End candle index")


class BacktestResult(BaseModel):
    """Backtest results."""
    
    total_return_pct: float = Field(description="Total return percentage")
    win_rate: float = Field(description="Win rate (0-1)")
    average_win: float = Field(description="Average winning trade")
    average_loss: float = Field(description="Average losing trade")
    profit_factor: float = Field(description="Profit factor (wins/losses)")
    max_drawdown_pct: float = Field(description="Maximum drawdown")
    sharpe_ratio: float = Field(description="Annualized Sharpe ratio")
    total_trades: int = Field(description="Total number of trades")
    winning_trades: int = Field(description="Number of winning trades")
    losing_trades: int = Field(description="Number of losing trades")
    equity_curve: list = Field(description="Equity curve over time")
    final_balance: float = Field(description="Final portfolio balance")