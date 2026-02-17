"""
Market Features Schema - OHLCV and derived market metrics.
Defines the structure for market data events and indicators.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional, Any


@dataclass
class OHLCV:
    """Open-High-Low-Close-Volume bar data."""
    
    open: float
    high: float
    low: float
    close: float
    volume: int
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class MarketFeatures:
    """Market data features derived from OHLCV bars."""
    
    # Price metrics
    last_price: float
    bid_price: float
    ask_price: float
    spread: float = field(init=False)
    
    # Volume metrics
    volume: int
    volume_sma_5: float
    volume_sma_20: float
    volume_ratio: float = field(init=False)
    
    # Price ranges
    high_52w: float
    low_52w: float
    price_range_52w: float = field(init=False)
    
    # Technical indicators
    sma_5: float
    sma_20: float
    sma_50: float
    ema_12: float
    ema_26: float
    macd: float
    macd_signal: float
    macd_histogram: float
    
    # Momentum
    rsi_14: float
    rsi_momentum: float
    stochastic_k: float
    stochastic_d: float
    
    # Volatility
    atr_14: float
    bollinger_upper: float
    bollinger_middle: float
    bollinger_lower: float
    bollinger_bandwidth: float
    
    # Returns
    return_1d: float
    return_5d: float
    return_20d: float
    return_252d: float
    
    # Correlations
    market_correlation: float
    sector_correlation: float
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Calculate derived fields."""
        self.spread = self.ask_price - self.bid_price
        self.volume_ratio = self.volume / max(self.volume_sma_20, 1)
        self.price_range_52w = self.high_52w - self.low_52w
        self.bollinger_bandwidth = self.bollinger_upper - self.bollinger_lower
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "last_price": self.last_price,
            "bid_price": self.bid_price,
            "ask_price": self.ask_price,
            "spread": self.spread,
            "volume": self.volume,
            "volume_sma_5": self.volume_sma_5,
            "volume_sma_20": self.volume_sma_20,
            "volume_ratio": self.volume_ratio,
            "high_52w": self.high_52w,
            "low_52w": self.low_52w,
            "price_range_52w": self.price_range_52w,
            "sma_5": self.sma_5,
            "sma_20": self.sma_20,
            "sma_50": self.sma_50,
            "ema_12": self.ema_12,
            "ema_26": self.ema_26,
            "macd": self.macd,
            "macd_signal": self.macd_signal,
            "macd_histogram": self.macd_histogram,
            "rsi_14": self.rsi_14,
            "rsi_momentum": self.rsi_momentum,
            "stochastic_k": self.stochastic_k,
            "stochastic_d": self.stochastic_d,
            "atr_14": self.atr_14,
            "bollinger_upper": self.bollinger_upper,
            "bollinger_middle": self.bollinger_middle,
            "bollinger_lower": self.bollinger_lower,
            "bollinger_bandwidth": self.bollinger_bandwidth,
            "return_1d": self.return_1d,
            "return_5d": self.return_5d,
            "return_20d": self.return_20d,
            "return_252d": self.return_252d,
            "market_correlation": self.market_correlation,
            "sector_correlation": self.sector_correlation,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class TickData:
    """High-frequency tick/quote data."""
    
    symbol: str
    bid: float
    ask: float
    bid_size: float
    ask_size: float
    last_price: float
    last_size: float
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "symbol": self.symbol,
            "bid": self.bid,
            "ask": self.ask,
            "bid_size": self.bid_size,
            "ask_size": self.ask_size,
            "last_price": self.last_price,
            "last_size": self.last_size,
            "timestamp": self.timestamp.isoformat(),
        }


# Market microstructure metrics
MARKET_MICROSTRUCTURE_FIELDS = {
    "spread": "Bid-ask spread",
    "spread_pct": "Spread as percentage of price",
    "mid_price": "Mid-point between bid and ask",
    "volume_imbalance": "Buy volume - sell volume",
    "order_book_depth": "Cumulative order book depth",
    "order_book_skew": "Asymmetry in order book",
    "liquidity_score": "Overall market liquidity metric",
}
