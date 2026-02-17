"""
Pydantic v2 schemas for feature service contracts.

Ensures:
- Strong typing for API responses
- Schema validation
- Feature versioning
- Downstream safety
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import List, Dict, Optional, Any
from datetime import datetime


class DataQualityReport(BaseModel):
    """Data quality audit results."""
    
    timestamp_monotonicity: int = Field(
        ...,
        description="Number of non-monotonic timestamp rows"
    )
    timestamp_gaps: int = Field(
        ...,
        description="Number of abnormal timestamp gaps"
    )
    duplicate_timestamps: int = Field(
        ...,
        description="Number of duplicate timestamps"
    )
    non_positive_prices: int = Field(
        ...,
        description="Number of rows with invalid prices"
    )
    non_positive_volume: int = Field(
        ...,
        description="Number of rows with zero/negative volume"
    )
    extreme_price_moves: int = Field(
        ...,
        description="Number of extreme single-candle moves (>50%)"
    )
    missing_values: int = Field(
        ...,
        description="Number of rows with NaN values"
    )
    total_rows: int = Field(
        ...,
        description="Total input rows processed"
    )


class FeatureMetadata(BaseModel):
    """Feature generation metadata."""
    
    feature_version: str = Field(
        ...,
        description="Feature schema version (e.g., '2.0')"
    )
    input_rows: int = Field(
        ...,
        description="Number of input OHLCV candles"
    )
    output_rows: int = Field(
        ...,
        description="Number of output rows with features"
    )
    warm_up_dropped: int = Field(
        ...,
        description="Number of rows dropped during warm-up"
    )
    feature_count: int = Field(
        ...,
        description="Total number of computed features"
    )
    generated_at: Optional[str] = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="ISO 8601 timestamp of generation"
    )
    quality_report: Optional[DataQualityReport] = Field(
        default=None,
        description="Data quality audit results"
    )


class FeatureRow(BaseModel):
    """Single feature row output."""
    
    # OHLCV
    open_time: float = Field(..., description="Candle open timestamp")
    open: float = Field(..., description="Open price")
    high: float = Field(..., description="High price")
    low: float = Field(..., description="Low price")
    close: float = Field(..., description="Close price")
    volume: float = Field(..., description="Trading volume")
    
    # Returns
    return_: float = Field(alias="return", description="Simple return")
    log_return: float = Field(..., description="Log return")
    
    # Trend Indicators
    ema_8: float = Field(..., description="EMA 8")
    ema_21: float = Field(..., description="EMA 21")
    ema_50: float = Field(..., description="EMA 50")
    ema_200: float = Field(..., description="EMA 200")
    ema_8_above_21: int = Field(..., description="EMA 8 > 21 signal")
    ema_21_above_50: int = Field(..., description="EMA 21 > 50 signal")
    ema_50_above_200: int = Field(..., description="EMA 50 > 200 signal")
    price_above_ema_200: int = Field(..., description="Price > EMA 200 signal")
    ema_8_21_spread: float = Field(..., description="EMA 8-21 spread")
    ema_21_50_spread: float = Field(..., description="EMA 21-50 spread")
    ema_50_200_spread: float = Field(..., description="EMA 50-200 spread")
    
    # Momentum Indicators
    rsi: float = Field(..., description="RSI (14)")
    stoch_rsi: float = Field(..., description="Stochastic RSI")
    stoch_rsi_k: float = Field(..., description="Stoch RSI K line")
    stoch_rsi_d: float = Field(..., description="Stoch RSI D line")
    roc: float = Field(..., description="Rate of Change (12)")
    macd: float = Field(..., description="MACD")
    macd_signal: float = Field(..., description="MACD Signal")
    macd_histogram: float = Field(..., description="MACD Histogram")
    
    # Volatility Indicators
    atr: float = Field(..., description="Average True Range")
    atr_pct: float = Field(..., description="ATR as % of close")
    bb_middle: float = Field(..., description="Bollinger Bands middle")
    bb_upper: float = Field(..., description="Bollinger Bands upper")
    bb_lower: float = Field(..., description="Bollinger Bands lower")
    bb_width: float = Field(..., description="Bollinger Bands width %")
    bb_position: float = Field(..., description="Price position in bands (0-100)")
    hist_volatility: float = Field(..., description="Annualized historical volatility %")
    
    # Volume Indicators
    volume_ma: float = Field(..., description="Volume moving average")
    volume_ratio: float = Field(..., description="Volume / Volume MA ratio")
    obv: float = Field(..., description="On-Balance Volume")
    obv_ma: float = Field(..., description="OBV moving average")
    vwap: float = Field(..., description="Volume-Weighted Average Price")
    price_vs_vwap: float = Field(..., description="Price - VWAP spread")
    
    # Price Action
    body_size: float = Field(..., description="Candle body size")
    upper_wick: float = Field(..., description="Upper wick length")
    lower_wick: float = Field(..., description="Lower wick length")
    wick_ratio: float = Field(..., description="Total wicks / body size")
    range: float = Field(..., description="High - Low range")
    range_pct: float = Field(..., description="Range as % of close")
    support: float = Field(..., description="Support level (20-period low)")
    resistance: float = Field(..., description="Resistance level (20-period high)")
    distance_to_support: float = Field(..., description="Distance to support %")
    distance_to_resistance: float = Field(..., description="Distance to resistance %")
    
    model_config = ConfigDict(populate_by_name=True)


class FeaturesResponse(BaseModel):
    """Complete feature service response."""
    
    metadata: FeatureMetadata = Field(
        ...,
        description="Feature generation metadata"
    )
    features: List[FeatureRow] = Field(
        ...,
        description="List of feature rows"
    )
    
    @field_validator("features")
    @classmethod
    def validate_features_count(cls, v: List[FeatureRow]) -> List[FeatureRow]:
        """Ensure features list is not empty."""
        if not v:
            raise ValueError("Features list cannot be empty")
        return v


class ErrorResponse(BaseModel):
    """Error response schema."""
    
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Error details")
    timestamp: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Error timestamp"
    )


class HealthStatus(BaseModel):
    """Service health status."""
    
    status: str = Field(..., description="Health status: healthy/degraded/unhealthy")
    timestamp: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Status timestamp"
    )
    version: str = Field(..., description="Service version")
