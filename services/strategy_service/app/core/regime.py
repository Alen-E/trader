"""Market regime classification engine."""
from typing import Tuple
from datetime import datetime
from collections import deque

from app.models.inputs import Features
from app.models.outputs import MarketRegime
from app.config import StrategyConfig, FilterConfig
from app.utils.logging import get_logger


logger = get_logger(__name__)


class RegimeClassifier:
    """Deterministic market regime classification engine.
    
    Classifies market regime based on technical indicators:
    - TRENDING_UP: Strong uptrend (ADX > 25, Price > SMA200)
    - TRENDING_DOWN: Strong downtrend (ADX > 25, Price < SMA200)
    - RANGING: Low trend strength (ADX < 20) with normal volatility
    - VOLATILE_UNCERTAIN: High volatility (ATR > 2x average)
    - LOW_LIQUIDITY: Insufficient volume
    - UNDEFINED: Unable to classify
    """
    
    def __init__(self, strategy_config: StrategyConfig = None, filter_config: FilterConfig = None):
        self.strategy_config = strategy_config or StrategyConfig()
        self.filter_config = filter_config or FilterConfig()
        self.regime_history: deque = deque(maxlen=10)
        self.atr_history: deque = deque(maxlen=100)
        self.hysteresis_count = 3  # Require 3 confirmations before regime change
    
    def classify(
        self,
        features: Features,
        timestamp: datetime
    ) -> Tuple[MarketRegime, float]:
        """Classify market regime deterministically.
        
        Args:
            features: Technical indicators
            timestamp: Current timestamp
            
        Returns:
            (regime, confidence_score)
        """
        
        # 1. Check for data issues
        if not self._validate_feature_data(features):
            return MarketRegime.UNDEFINED, 0.0
        
        # Track ATR for volatility detection
        self.atr_history.append(features.atr_14)
        
        # 2. Check for extreme volatility
        if self._is_volatile_uncertain(features):
            confidence = self._calculate_volatility_confidence(features)
            self.regime_history.append((timestamp, MarketRegime.VOLATILE_UNCERTAIN))
            logger.info(
                "regime_volatile",
                atr=features.atr_14,
                atr_avg=self._get_average_atr(),
                confidence=confidence
            )
            return MarketRegime.VOLATILE_UNCERTAIN, confidence
        
        # 3. Check for low liquidity
        if self._is_low_liquidity(features):
            confidence = self._calculate_liquidity_confidence(features)
            self.regime_history.append((timestamp, MarketRegime.LOW_LIQUIDITY))
            logger.info(
                "regime_low_liquidity",
                volume_ratio=features.volume_24h / features.volume_sma_20 if features.volume_sma_20 > 0 else 0,
                confidence=confidence
            )
            return MarketRegime.LOW_LIQUIDITY, confidence
        
        # 4. Classify trend
        regime, confidence = self._classify_trend(features)
        
        # 5. Apply hysteresis if we have recent history
        if len(self.regime_history) > 0:
            last_regime = self.regime_history[-1][1]
            if regime != last_regime:
                # Only switch if we've seen the new regime enough times
                regime_count = sum(
                    1 for _, r in list(self.regime_history)[-self.hysteresis_count:]
                    if r == regime
                )
                if regime_count < self.hysteresis_count:
                    regime = last_regime
                    confidence *= 0.8  # Reduce confidence due to hysteresis
        
        self.regime_history.append((timestamp, regime))
        
        logger.info(
            "regime_classified",
            regime=regime.value,
            confidence=confidence,
            adx=features.adx
        )
        
        return regime, confidence
    
    def _validate_feature_data(self, features: Features) -> bool:
        """Check if feature data is valid."""
        # Check for NaN or infinite values
        required_fields = [
            features.sma_50, features.sma_200, features.close,
            features.adx, features.atr_14, features.volume_24h,
            features.volume_sma_20
        ]
        
        for value in required_fields:
            if value is None or not (isinstance(value, (int, float)) and value == value):  # NaN check
                return False
            if isinstance(value, float) and not (-1e10 < value < 1e10):
                return False
        
        return True
    
    def _is_volatile_uncertain(self, features: Features) -> bool:
        """Check if market is experiencing volatile/uncertain conditions."""
        avg_atr = self._get_average_atr()
        
        if avg_atr is None or avg_atr == 0:
            return False
        
        atr_ratio = features.atr_14 / avg_atr
        return atr_ratio > self.filter_config.volatility_spike_threshold
    
    def _is_low_liquidity(self, features: Features) -> bool:
        """Check if volume is unusually low (low liquidity)."""
        if features.volume_sma_20 == 0:
            return True
        
        volume_ratio = features.volume_24h / features.volume_sma_20
        return volume_ratio < 0.5
    
    def _classify_trend(self, features: Features) -> Tuple[MarketRegime, float]:
        """Classify trend direction and strength.
        
        Logic:
        - ADX > 25: Strong trend detected
        - ADX < 20: Ranging market
        - 20 <= ADX <= 25: Transitional
        """
        
        if features.adx < self.strategy_config.adx_ranging_threshold:
            # Ranging market
            confidence = 1.0 - (features.adx / self.strategy_config.adx_ranging_threshold) * 0.3
            return MarketRegime.RANGING, max(0.5, confidence)
        
        if features.adx > self.strategy_config.adx_trending_threshold:
            # Trending market - determine direction
            # Use SMA200 as primary trend direction indicator
            if features.close > features.sma_200:
                # Price above 200 SMA = Uptrend
                confidence = self._calculate_uptrend_confidence(features)
                return MarketRegime.TRENDING_UP, confidence
            else:
                # Price below 200 SMA = Downtrend
                confidence = self._calculate_downtrend_confidence(features)
                return MarketRegime.TRENDING_DOWN, confidence
        
        # Transitional state (20 < ADX < 25)
        if features.close > features.sma_200:
            confidence = 0.5 + (features.adx - self.strategy_config.adx_ranging_threshold) / 10
            return MarketRegime.TRENDING_UP, min(0.7, confidence)
        else:
            confidence = 0.5 + (features.adx - self.strategy_config.adx_ranging_threshold) / 10
            return MarketRegime.TRENDING_DOWN, min(0.7, confidence)
    
    def _calculate_uptrend_confidence(self, features: Features) -> float:
        """Calculate confidence in uptrend classification."""
        confidence = 0.6  # Base confidence
        
        # Bonus if SMA50 > SMA200
        if features.sma_50 > features.sma_200:
            confidence += 0.15
        
        # Bonus if price > SMA50
        if features.close > features.sma_50:
            confidence += 0.1
        
        # Bonus if MACD positive
        if features.macd_histogram > 0:
            confidence += 0.1
        
        # ADX strength bonus
        adx_strength = min((features.adx - self.strategy_config.adx_trending_threshold) / 30, 0.15)
        confidence += adx_strength
        
        return min(1.0, confidence)
    
    def _calculate_downtrend_confidence(self, features: Features) -> float:
        """Calculate confidence in downtrend classification."""
        confidence = 0.6  # Base confidence
        
        # Bonus if SMA50 < SMA200
        if features.sma_50 < features.sma_200:
            confidence += 0.15
        
        # Bonus if price < SMA50
        if features.close < features.sma_50:
            confidence += 0.1
        
        # Bonus if MACD negative
        if features.macd_histogram < 0:
            confidence += 0.1
        
        # ADX strength bonus
        adx_strength = min((features.adx - self.strategy_config.adx_trending_threshold) / 30, 0.15)
        confidence += adx_strength
        
        return min(1.0, confidence)
    
    def _calculate_volatility_confidence(self, features: Features) -> float:
        """Calculate confidence in volatile/uncertain classification."""
        avg_atr = self._get_average_atr()
        if avg_atr is None or avg_atr == 0:
            return 0.7
        
        atr_ratio = features.atr_14 / avg_atr
        # Higher ATR ratio = higher confidence in volatility
        confidence = min(1.0, 0.6 + (atr_ratio - self.filter_config.volatility_spike_threshold) * 0.1)
        return confidence
    
    def _calculate_liquidity_confidence(self, features: Features) -> float:
        """Calculate confidence in low liquidity classification."""
        if features.volume_sma_20 == 0:
            return 1.0
        
        volume_ratio = features.volume_24h / features.volume_sma_20
        # Lower volume ratio = higher confidence
        confidence = min(1.0, 1.0 - volume_ratio * 0.5)
        return confidence
    
    def _get_average_atr(self) -> float:
        """Get rolling average ATR from history."""
        if not self.atr_history:
            return None
        
        return sum(self.atr_history) / len(self.atr_history)
