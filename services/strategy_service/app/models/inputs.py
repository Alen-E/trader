"""Input schemas from Phase 2 (Feature Engineering Service)."""
from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime
from typing import Optional


class Features(BaseModel):
    """Technical indicators from Phase 2."""
    
    # Trend Indicators
    sma_50: float = Field(..., description="50-period Simple Moving Average")
    sma_200: float = Field(..., description="200-period Simple Moving Average")
    ema_20: float = Field(..., description="20-period Exponential Moving Average")
    adx: float = Field(..., ge=0, le=100, description="Average Directional Index")
    
    # Momentum Indicators
    rsi_14: float = Field(..., ge=0, le=100, description="14-period RSI")
    macd: float = Field(..., description="MACD line")
    macd_signal: float = Field(..., description="MACD signal line")
    macd_histogram: float = Field(..., description="MACD histogram")
    
    # Volatility Indicators
    atr_14: float = Field(..., gt=0, description="14-period ATR")
    bollinger_upper: float = Field(..., description="Upper Bollinger Band")
    bollinger_lower: float = Field(..., description="Lower Bollinger Band")
    
    # Volume
    volume_24h: float = Field(..., ge=0, description="24-hour volume")
    volume_sma_20: float = Field(..., ge=0, description="20-period volume SMA")
    
    # Price (OHLC)
    open: float = Field(..., gt=0)
    high: float = Field(..., gt=0)
    low: float = Field(..., gt=0)
    close: float = Field(..., gt=0)
    
    # Optional Market Structure
    support_level: Optional[float] = None
    resistance_level: Optional[float] = None
    
    @field_validator('high')
    def validate_high(cls, v, info):
        """Ensure high >= low."""
        if 'low' in info.data and v < info.data['low']:
            raise ValueError("High must be >= Low")
        return v
    
    @field_validator('low')
    def validate_low(cls, v, info):
        """Ensure low <= high."""
        if 'high' in info.data and v > info.data['high']:
            raise ValueError("Low must be <= High")
        return v
    
    @field_validator('close')
    def validate_close(cls, v, info):
        """Ensure close is between low and high."""
        if 'low' in info.data and 'high' in info.data:
            if v < info.data['low'] or v > info.data['high']:
                raise ValueError("Close must be between Low and High")
        return v
    
    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "sma_50": 50123.45,
                "sma_200": 49856.10,
                "ema_20": 50234.56,
                "adx": 28.5,
                "rsi_14": 55.2,
                "macd": 145.50,
                "macd_signal": 140.20,
                "macd_histogram": 5.30,
                "atr_14": 250.75,
                "bollinger_upper": 50800.00,
                "bollinger_lower": 49500.00,
                "volume_24h": 1500000000.0,
                "volume_sma_20": 1200000000.0,
                "open": 50100.00,
                "high": 50500.00,
                "low": 50000.00,
                "close": 50200.00,
                "support_level": 49750.00,
                "resistance_level": 50750.00
            }
        }
    )


class Metadata(BaseModel):
    """Data quality metadata from Phase 2."""
    
    phase2_version: str = Field(..., description="e.g., 'phase2-v1.0.0'")
    data_quality_score: float = Field(..., ge=0.0, le=1.0, description="Quality score from Phase 2")
    feature_count: int = Field(..., gt=0, description="Number of features present")
    missing_features: Optional[list[str]] = None


class FeatureData(BaseModel):
    """Complete input from Phase 2 (Feature Engineering Service)."""
    
    timestamp: datetime = Field(..., description="Exact timestamp of data point")
    symbol: str = Field(..., pattern=r'^[A-Z]+/[A-Z]+$', description="e.g., 'BTC/USD'")
    exchange: str = Field(..., description="e.g., 'coinbase'")
    features: Features
    metadata: Metadata
    
    @field_validator('timestamp')
    def validate_timestamp_not_future(cls, v):
        """Ensure timestamp is not in the future."""
        if v > datetime.utcnow():
            raise ValueError("Timestamp cannot be in the future")
        return v
    
    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "timestamp": "2026-01-10T14:30:00Z",
                "symbol": "BTC/USD",
                "exchange": "coinbase",
                "features": {
                    "sma_50": 50123.45,
                    "sma_200": 49856.10,
                    "ema_20": 50234.56,
                    "adx": 28.5,
                    "rsi_14": 55.2,
                    "macd": 145.50,
                    "macd_signal": 140.20,
                    "macd_histogram": 5.30,
                    "atr_14": 250.75,
                    "bollinger_upper": 50800.00,
                    "bollinger_lower": 49500.00,
                    "volume_24h": 1500000000.0,
                    "volume_sma_20": 1200000000.0,
                    "open": 50100.00,
                    "high": 50500.00,
                    "low": 50000.00,
                    "close": 50200.00,
                    "support_level": 49750.00,
                    "resistance_level": 50750.00
                },
                "metadata": {
                    "phase2_version": "phase2-v1.0.0",
                    "data_quality_score": 0.95,
                    "feature_count": 19,
                    "missing_features": None
                }
            }
        }
    )