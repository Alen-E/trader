"""Rule-based trading strategy engine."""
from typing import Tuple
from datetime import datetime

from app.models.inputs import Features
from app.models.outputs import SignalType, MarketRegime
from app.config import StrategyConfig
from app.utils.logging import get_logger


logger = get_logger(__name__)


class StrategyEngine:
    """Rule-based strategy engine.
    
    Implements the Adaptive Trend-Momentum Strategy (ATMS):
    - Long entries: Bullish trend with momentum confirmation
    - Short entries: Bearish trend with momentum confirmation
    - Hold/No-Trade: Insufficient conditions
    """
    
    def __init__(self, config: StrategyConfig):
        self.config = config
    
    def generate_signal(
        self,
        features: Features,
        regime: MarketRegime,
        timestamp: datetime
    ) -> Tuple[SignalType, float, list[str]]:
        """Generate trading signal based on features and regime.
        
        Args:
            features: Technical indicators
            regime: Current market regime
            timestamp: Current timestamp
            
        Returns:
            (signal_type, signal_strength, entry_reasons)
        """
        
        # Check long entry conditions
        long_entry, long_reasons = self._check_long_entry(features, regime)
        
        # Check short entry conditions
        short_entry, short_reasons = self._check_short_entry(features, regime)
        
        # Determine signal type (mutual exclusion: cannot be both long and short)
        if long_entry and not short_entry:
            signal_strength = self._calculate_signal_strength(features, SignalType.LONG)
            logger.info(
                "signal_long_entry",
                reasons=long_reasons,
                strength=signal_strength
            )
            return SignalType.LONG, signal_strength, long_reasons
        
        elif short_entry and not long_entry:
            signal_strength = self._calculate_signal_strength(features, SignalType.SHORT)
            logger.info(
                "signal_short_entry",
                reasons=short_reasons,
                strength=signal_strength
            )
            return SignalType.SHORT, signal_strength, short_reasons
        
        else:
            # Both conditions met (rare) or neither met: HOLD
            logger.debug(
                "signal_no_entry",
                long_ready=long_entry,
                short_ready=short_entry
            )
            return SignalType.HOLD, 0.0, ["No clear entry conditions met"]
    
    def _check_long_entry(self, features: Features, regime: MarketRegime) -> Tuple[bool, list[str]]:
        """Check if all long entry conditions are met.
        
        Requirements:
        1. Regime: TRENDING_UP or RANGING
        2. Price > SMA50
        3. SMA50 > SMA200
        4. ADX > 20
        5. MACD > MACD_Signal (bullish)
        6. RSI in range [40, 70]
        7. Volume > 1.2x average
        8. Price within Bollinger Bands
        """
        reasons = []
        
        # 1. Regime check
        if regime not in [MarketRegime.TRENDING_UP, MarketRegime.RANGING]:
            return False, [f"Regime {regime.value} not suitable for LONG"]
        
        # 2. Price > SMA50
        if features.close <= features.sma_50 * (1 - self.config.price_above_sma_margin):
            return False, [f"Price {features.close:.2f} <= SMA50 {features.sma_50:.2f}"]
        reasons.append(f"Price {features.close:.2f} > SMA50 {features.sma_50:.2f}")
        
        # 3. SMA50 > SMA200
        if features.sma_50 <= features.sma_200:
            return False, [f"SMA50 {features.sma_50:.2f} <= SMA200 {features.sma_200:.2f}"]
        reasons.append(f"SMA50 {features.sma_50:.2f} > SMA200 {features.sma_200:.2f}")
        
        # 4. ADX > 20
        if features.adx < self.config.adx_ranging_threshold:
            return False, [f"ADX {features.adx:.1f} < {self.config.adx_ranging_threshold}"]
        reasons.append(f"ADX {features.adx:.1f} > {self.config.adx_ranging_threshold}")
        
        # 5. MACD bullish
        if features.macd <= features.macd_signal:
            return False, [f"MACD {features.macd:.2f} <= Signal {features.macd_signal:.2f}"]
        reasons.append(f"MACD {features.macd:.2f} > Signal {features.macd_signal:.2f} (bullish)")
        
        # 6. RSI in range
        if features.rsi_14 < self.config.rsi_long_min or features.rsi_14 > self.config.rsi_long_max:
            return False, [f"RSI {features.rsi_14:.1f} outside range [{self.config.rsi_long_min}, {self.config.rsi_long_max}]"]
        reasons.append(f"RSI {features.rsi_14:.1f} in range [{self.config.rsi_long_min}, {self.config.rsi_long_max}]")
        
        # 7. Volume confirmation
        if features.volume_sma_20 > 0:
            volume_ratio = features.volume_24h / features.volume_sma_20
            if volume_ratio < self.config.volume_multiplier:
                return False, [f"Volume ratio {volume_ratio:.2f} < {self.config.volume_multiplier}"]
            reasons.append(f"Volume ratio {volume_ratio:.2f} > {self.config.volume_multiplier}")
        
        # 8. Bollinger Bands check
        if features.close < features.bollinger_lower:
            return False, [f"Price {features.close:.2f} < Lower BB {features.bollinger_lower:.2f}"]
        if features.close > features.bollinger_upper * 0.95:
            return False, [f"Price {features.close:.2f} > Upper BB {features.bollinger_upper * 0.95:.2f}"]
        reasons.append("Price within Bollinger Bands")
        
        return True, reasons
    
    def _check_short_entry(self, features: Features, regime: MarketRegime) -> Tuple[bool, list[str]]:
        """Check if all short entry conditions are met.
        
        Requirements:
        1. Regime: TRENDING_DOWN or RANGING
        2. Price < SMA50
        3. SMA50 < SMA200
        4. ADX > 20
        5. MACD < MACD_Signal (bearish)
        6. RSI in range [30, 60]
        7. Volume > 1.2x average
        8. Price within Bollinger Bands
        """
        reasons = []
        
        # 1. Regime check
        if regime not in [MarketRegime.TRENDING_DOWN, MarketRegime.RANGING]:
            return False, [f"Regime {regime.value} not suitable for SHORT"]
        
        # 2. Price < SMA50
        if features.close >= features.sma_50 * (1 + self.config.price_above_sma_margin):
            return False, [f"Price {features.close:.2f} >= SMA50 {features.sma_50:.2f}"]
        reasons.append(f"Price {features.close:.2f} < SMA50 {features.sma_50:.2f}")
        
        # 3. SMA50 < SMA200
        if features.sma_50 >= features.sma_200:
            return False, [f"SMA50 {features.sma_50:.2f} >= SMA200 {features.sma_200:.2f}"]
        reasons.append(f"SMA50 {features.sma_50:.2f} < SMA200 {features.sma_200:.2f}")
        
        # 4. ADX > 20
        if features.adx < self.config.adx_ranging_threshold:
            return False, [f"ADX {features.adx:.1f} < {self.config.adx_ranging_threshold}"]
        reasons.append(f"ADX {features.adx:.1f} > {self.config.adx_ranging_threshold}")
        
        # 5. MACD bearish
        if features.macd >= features.macd_signal:
            return False, [f"MACD {features.macd:.2f} >= Signal {features.macd_signal:.2f}"]
        reasons.append(f"MACD {features.macd:.2f} < Signal {features.macd_signal:.2f} (bearish)")
        
        # 6. RSI in range
        if features.rsi_14 < self.config.rsi_short_min or features.rsi_14 > self.config.rsi_short_max:
            return False, [f"RSI {features.rsi_14:.1f} outside range [{self.config.rsi_short_min}, {self.config.rsi_short_max}]"]
        reasons.append(f"RSI {features.rsi_14:.1f} in range [{self.config.rsi_short_min}, {self.config.rsi_short_max}]")
        
        # 7. Volume confirmation
        if features.volume_sma_20 > 0:
            volume_ratio = features.volume_24h / features.volume_sma_20
            if volume_ratio < self.config.volume_multiplier:
                return False, [f"Volume ratio {volume_ratio:.2f} < {self.config.volume_multiplier}"]
            reasons.append(f"Volume ratio {volume_ratio:.2f} > {self.config.volume_multiplier}")
        
        # 8. Bollinger Bands check
        if features.close > features.bollinger_upper:
            return False, [f"Price {features.close:.2f} > Upper BB {features.bollinger_upper:.2f}"]
        if features.close < features.bollinger_lower * 1.05:
            return False, [f"Price {features.close:.2f} < Lower BB {features.bollinger_lower * 1.05:.2f}"]
        reasons.append("Price within Bollinger Bands")
        
        return True, reasons
    
    def _calculate_signal_strength(self, features: Features, signal_type: SignalType) -> float:
        """Calculate signal strength (0.0-1.0) based on indicator agreement.
        
        Score components:
        - MACD strength: 0.3
        - RSI strength: 0.2
        - Trend strength (ADX): 0.25
        - Volume confirmation: 0.15
        - BB position: 0.1
        """
        score = 0.0
        
        # 1. MACD strength (0.3)
        macd_strength = self._calculate_macd_strength(features)
        score += macd_strength * 0.3
        
        # 2. RSI strength (0.2)
        rsi_strength = self._calculate_rsi_strength(features)
        score += rsi_strength * 0.2
        
        # 3. Trend strength via ADX (0.25)
        adx_strength = min(features.adx / 50, 1.0)  # Normalize to 50
        score += adx_strength * 0.25
        
        # 4. Volume confirmation (0.15)
        volume_strength = self._calculate_volume_strength(features)
        score += volume_strength * 0.15
        
        # 5. Bollinger Band position (0.1)
        bb_strength = self._calculate_bb_strength(features, signal_type)
        score += bb_strength * 0.1
        
        return min(1.0, max(0.0, score))
    
    def _calculate_macd_strength(self, features: Features) -> float:
        """Calculate MACD strength contribution (0-1)."""
        # Histogram magnitude as percentage of MACD
        if features.macd == 0:
            return 0.5
        
        histogram_pct = abs(features.macd_histogram / features.macd)
        return min(1.0, histogram_pct)
    
    def _calculate_rsi_strength(self, features: Features) -> float:
        """Calculate RSI strength contribution (0-1)."""
        # Distance from neutral (50)
        distance_from_neutral = abs(features.rsi_14 - 50) / 50
        return min(1.0, distance_from_neutral)
    
    def _calculate_volume_strength(self, features: Features) -> float:
        """Calculate volume confirmation strength (0-1)."""
        if features.volume_sma_20 == 0:
            return 0.5
        
        volume_ratio = features.volume_24h / features.volume_sma_20
        # Strength increases with volume ratio, capped at 2x
        return min(1.0, volume_ratio / 2.0)
    
    def _calculate_bb_strength(self, features: Features, signal_type: SignalType) -> float:
        """Calculate Bollinger Band position strength (0-1)."""
        bb_range = features.bollinger_upper - features.bollinger_lower
        if bb_range == 0:
            return 0.5
        
        if signal_type == SignalType.LONG:
            # For longs, position closer to lower BB is stronger
            distance_from_lower = features.close - features.bollinger_lower
            strength = 1.0 - (distance_from_lower / bb_range)
        else:
            # For shorts, position closer to upper BB is stronger
            distance_from_upper = features.bollinger_upper - features.close
            strength = 1.0 - (distance_from_upper / bb_range)
        
        return max(0.0, min(1.0, strength))