"""Feature Snapshot Builder - Live inference feature generation.

Builds features for online inference matching Phase 1 training schema exactly.
Read-only, no state mutation.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, Tuple
import hashlib
import json
from enum import Enum


class MarketRegime(str, Enum):
    """Market regime classification."""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING = "ranging"
    CHOPPY = "choppy"
    BREAKOUT = "breakout"


@dataclass
class FeatureSnapshot:
    """Live inference feature snapshot.
    
    Immutable snapshot of all features at a point in time.
    Must exactly match Phase 1 training schema.
    """
    
    # Identification
    timestamp: datetime
    symbol: str
    snapshot_id: str
    
    # Market features
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: float
    
    # Technical indicators (from current bar)
    sma_9: float
    sma_20: float
    sma_50: float
    sma_200: float
    
    ema_12: float
    ema_26: float
    
    rsi_14: float
    macd: float
    macd_signal: float
    macd_histogram: float
    
    atr_14: float
    
    bb_upper: float
    bb_middle: float
    bb_lower: float
    
    # Volume indicators
    obv: float
    volume_sma: float
    volume_ratio: float
    
    # Volatility
    volatility_14: float
    
    # Regime
    market_regime: MarketRegime = MarketRegime.RANGING
    regime_confidence: float = 0.5
    
    # Position info (if available)
    position_size: float = 0.0
    unrealized_pnl: float = 0.0
    
    # Data quality
    data_completeness: float = 1.0
    missing_indicators: int = 0
    
    def validate(self) -> Tuple[bool, str]:
        """Validate feature snapshot.
        
        Returns:
            (is_valid, error_message)
        """
        # Check for NaN values
        for attr in ['close_price', 'volume', 'sma_50', 'rsi_14']:
            val = getattr(self, attr, None)
            if val is None or (isinstance(val, float) and val != val):  # NaN check
                return False, f"{attr} is NaN or None"
        
        # Check for reasonable ranges
        if self.rsi_14 < 0 or self.rsi_14 > 100:
            return False, f"RSI {self.rsi_14} out of range [0, 100]"
        
        if self.data_completeness < 0.8:
            return False, f"Data completeness {self.data_completeness} below threshold"
        
        return True, ""
    
    def get_feature_hash(self) -> str:
        """Get SHA256 hash of features (for validation against model).
        
        Hash includes all indicators but excludes timestamp/identification
        to ensure reproducibility across time.
        
        Returns:
            SHA256 hash of feature values
        """
        # Get all numeric features (excluding id fields)
        feature_dict = {
            'open': self.open_price,
            'high': self.high_price,
            'low': self.low_price,
            'close': self.close_price,
            'volume': self.volume,
            'sma_9': self.sma_9,
            'sma_20': self.sma_20,
            'sma_50': self.sma_50,
            'sma_200': self.sma_200,
            'ema_12': self.ema_12,
            'ema_26': self.ema_26,
            'rsi_14': self.rsi_14,
            'macd': self.macd,
            'macd_signal': self.macd_signal,
            'macd_histogram': self.macd_histogram,
            'atr_14': self.atr_14,
            'bb_upper': self.bb_upper,
            'bb_middle': self.bb_middle,
            'bb_lower': self.bb_lower,
            'obv': self.obv,
            'volume_sma': self.volume_sma,
            'volume_ratio': self.volume_ratio,
            'volatility_14': self.volatility_14,
            'regime': self.market_regime.value,
            'regime_confidence': self.regime_confidence,
        }
        
        # Sort keys for determinism
        sorted_str = json.dumps(feature_dict, default=str, sort_keys=True)
        return hashlib.sha256(sorted_str.encode()).hexdigest()
    
    def to_model_input(self) -> Dict[str, float]:
        """Convert to model input dictionary.
        
        Flattens all features into single dict with standardized naming.
        
        Returns:
            Dictionary suitable for model.predict()
        """
        return {
            'open': self.open_price,
            'high': self.high_price,
            'low': self.low_price,
            'close': self.close_price,
            'volume': self.volume,
            'sma_9': self.sma_9,
            'sma_20': self.sma_20,
            'sma_50': self.sma_50,
            'sma_200': self.sma_200,
            'ema_12': self.ema_12,
            'ema_26': self.ema_26,
            'rsi_14': self.rsi_14,
            'macd': self.macd,
            'macd_signal': self.macd_signal,
            'macd_histogram': self.macd_histogram,
            'atr_14': self.atr_14,
            'bb_upper': self.bb_upper,
            'bb_middle': self.bb_middle,
            'bb_lower': self.bb_lower,
            'obv': self.obv,
            'volume_sma': self.volume_sma,
            'volume_ratio': self.volume_ratio,
            'volatility_14': self.volatility_14,
            'position_size': self.position_size,
            'unrealized_pnl': self.unrealized_pnl,
        }
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'timestamp': self.timestamp.isoformat(),
            'symbol': self.symbol,
            'snapshot_id': self.snapshot_id,
            'open': self.open_price,
            'high': self.high_price,
            'low': self.low_price,
            'close': self.close_price,
            'volume': self.volume,
            'sma_9': self.sma_9,
            'sma_20': self.sma_20,
            'sma_50': self.sma_50,
            'sma_200': self.sma_200,
            'ema_12': self.ema_12,
            'ema_26': self.ema_26,
            'rsi_14': self.rsi_14,
            'macd': self.macd,
            'macd_signal': self.macd_signal,
            'macd_histogram': self.macd_histogram,
            'atr_14': self.atr_14,
            'bb_upper': self.bb_upper,
            'bb_middle': self.bb_middle,
            'bb_lower': self.bb_lower,
            'obv': self.obv,
            'volume_sma': self.volume_sma,
            'volume_ratio': self.volume_ratio,
            'volatility_14': self.volatility_14,
            'market_regime': self.market_regime.value,
            'regime_confidence': self.regime_confidence,
            'position_size': self.position_size,
            'unrealized_pnl': self.unrealized_pnl,
            'data_completeness': self.data_completeness,
            'missing_indicators': self.missing_indicators,
        }


class FeatureSnapshotBuilder:
    """Builds feature snapshots from live market data.
    
    Read-only builder - does not mutate any state.
    Matches Phase 1 training schema exactly.
    """
    
    def __init__(self):
        """Initialize builder."""
        pass
    
    def build_snapshot(
        self,
        timestamp: datetime,
        symbol: str,
        snapshot_id: str,
        market_data: Dict,
        indicators: Dict,
        position_data: Optional[Dict] = None,
    ) -> FeatureSnapshot:
        """Build feature snapshot from market data and indicators.
        
        Args:
            timestamp: Current timestamp
            symbol: Trading symbol
            snapshot_id: Unique snapshot ID
            market_data: OHLCV data {open, high, low, close, volume}
            indicators: Technical indicators {sma_50, rsi_14, etc}
            position_data: Optional position data {size, unrealized_pnl}
        
        Returns:
            FeatureSnapshot ready for inference
        """
        # Extract market data
        open_price = market_data.get('open', 0.0)
        high_price = market_data.get('high', 0.0)
        low_price = market_data.get('low', 0.0)
        close_price = market_data.get('close', 0.0)
        volume = market_data.get('volume', 0.0)
        
        # Extract indicators
        sma_9 = indicators.get('sma_9', close_price)
        sma_20 = indicators.get('sma_20', close_price)
        sma_50 = indicators.get('sma_50', close_price)
        sma_200 = indicators.get('sma_200', close_price)
        ema_12 = indicators.get('ema_12', close_price)
        ema_26 = indicators.get('ema_26', close_price)
        rsi_14 = indicators.get('rsi_14', 50.0)
        macd = indicators.get('macd', 0.0)
        macd_signal = indicators.get('macd_signal', 0.0)
        macd_histogram = indicators.get('macd_histogram', 0.0)
        atr_14 = indicators.get('atr_14', 0.0)
        bb_upper = indicators.get('bb_upper', high_price)
        bb_middle = indicators.get('bb_middle', close_price)
        bb_lower = indicators.get('bb_lower', low_price)
        obv = indicators.get('obv', 0.0)
        volume_sma = indicators.get('volume_sma', volume)
        volatility_14 = indicators.get('volatility_14', 0.01)
        
        # Calculate volume ratio
        volume_ratio = volume / volume_sma if volume_sma > 0 else 1.0
        
        # Extract regime
        regime_str = indicators.get('market_regime', 'ranging')
        try:
            regime = MarketRegime(regime_str)
        except ValueError:
            regime = MarketRegime.RANGING
        
        regime_confidence = indicators.get('regime_confidence', 0.5)
        
        # Extract position data
        position_size = 0.0
        unrealized_pnl = 0.0
        if position_data:
            position_size = position_data.get('size', 0.0)
            unrealized_pnl = position_data.get('unrealized_pnl', 0.0)
        
        # Calculate data completeness
        missing_indicators = sum(1 for v in indicators.values() if v is None or (isinstance(v, float) and v != v))
        data_completeness = max(0.0, 1.0 - (missing_indicators / 25))
        
        # Create snapshot
        snapshot = FeatureSnapshot(
            timestamp=timestamp,
            symbol=symbol,
            snapshot_id=snapshot_id,
            open_price=open_price,
            high_price=high_price,
            low_price=low_price,
            close_price=close_price,
            volume=volume,
            sma_9=sma_9,
            sma_20=sma_20,
            sma_50=sma_50,
            sma_200=sma_200,
            ema_12=ema_12,
            ema_26=ema_26,
            rsi_14=rsi_14,
            macd=macd,
            macd_signal=macd_signal,
            macd_histogram=macd_histogram,
            atr_14=atr_14,
            bb_upper=bb_upper,
            bb_middle=bb_middle,
            bb_lower=bb_lower,
            obv=obv,
            volume_sma=volume_sma,
            volume_ratio=volume_ratio,
            volatility_14=volatility_14,
            market_regime=regime,
            regime_confidence=regime_confidence,
            position_size=position_size,
            unrealized_pnl=unrealized_pnl,
            data_completeness=data_completeness,
            missing_indicators=missing_indicators,
        )
        
        return snapshot
