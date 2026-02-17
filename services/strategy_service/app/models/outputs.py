"""Output schemas to Phase 4 (Risk Management Service)."""
from enum import Enum
from uuid import UUID, uuid4
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class SignalType(str, Enum):
    """Trading signal types."""
    LONG = "LONG"
    SHORT = "SHORT"
    HOLD = "HOLD"
    NO_TRADE = "NO_TRADE"


class MarketRegime(str, Enum):
    """Market regime classification."""
    TRENDING_UP = "TRENDING_UP"
    TRENDING_DOWN = "TRENDING_DOWN"
    RANGING = "RANGING"
    VOLATILE_UNCERTAIN = "VOLATILE_UNCERTAIN"
    LOW_LIQUIDITY = "LOW_LIQUIDITY"
    UNDEFINED = "UNDEFINED"


class TradeIntent(BaseModel):
    """Output signal for Phase 4 Risk Management Service.
    
    This is the main signal sent from Strategy Service to Risk Service.
    Contains all information needed for position sizing and risk checks.
    """
    
    # Identity
    intent_id: UUID = Field(default_factory=uuid4, description="Unique signal identifier")
    timestamp: datetime = Field(..., description="Signal generation time")
    strategy_version: str = Field(..., description="e.g., 'phase3-v1.0.0'")
    
    # Symbol
    symbol: str = Field(..., pattern=r'^[A-Z]+/[A-Z]+$', description="e.g., 'BTC/USD'")
    exchange: str = Field(..., description="e.g., 'coinbase'")
    
    # Signal
    signal_type: SignalType = Field(..., description="Entry signal type")
    signal_strength: float = Field(..., ge=0.0, le=1.0, description="Signal strength 0-1")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence 0-1")
    
    # Context
    regime: MarketRegime = Field(..., description="Current market regime")
    regime_confidence: float = Field(..., ge=0.0, le=1.0, description="Regime confidence 0-1")
    
    # Reasoning
    entry_reasons: list[str] = Field(default_factory=list, description="List of reasons for signal")
    rejection_reasons: Optional[list[str]] = None
    
    # Parameters (suggestions for Phase 4/5)
    suggested_entry_price: Optional[float] = None
    suggested_stop_loss: Optional[float] = None
    suggested_take_profit: Optional[float] = None
    max_hold_duration_seconds: Optional[int] = None
    
    # Metadata
    features_used: list[str] = Field(..., description="List of indicator names used")
    cooldown_until: Optional[datetime] = None
    next_evaluation_time: datetime = Field(..., description="When to re-evaluate signal")
    
    # Audit Trail
    processing_time_ms: int = Field(..., ge=0, description="Signal generation time")
    filters_applied: list[str] = Field(default_factory=list, description="Safety filters applied")
    filters_passed: bool = Field(..., description="Whether all safety filters passed")
    
    model_config = ConfigDict(
        json_schema_extra = {
            "example": {
                "intent_id": "123e4567-e89b-12d3-a456-426614174000",
                "timestamp": "2026-01-10T14:30:00Z",
                "strategy_version": "phase3-v1.0.0",
                "symbol": "BTC/USD",
                "exchange": "coinbase",
                "signal_type": "LONG",
                "signal_strength": 0.75,
                "confidence": 0.78,
                "regime": "TRENDING_UP",
                "regime_confidence": 0.85,
                "entry_reasons": ["MACD bullish crossover", "Price > SMA50", "RSI oversold recovery"],
                "rejection_reasons": None,
                "suggested_entry_price": 50000.0,
                "suggested_stop_loss": 49000.0,
                "suggested_take_profit": 51500.0,
                "max_hold_duration_seconds": 14400,
                "features_used": ["macd", "sma_50", "rsi_14", "atr_14"],
                "cooldown_until": None,
                "next_evaluation_time": "2026-01-10T14:35:00Z",
                "processing_time_ms": 45,
                "filters_applied": ["overtrading_check", "volatility_check", "regime_check"],
                "filters_passed": True
            }
        }
    )