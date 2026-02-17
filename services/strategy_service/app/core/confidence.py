"""Confidence scoring for trading signals."""
from typing import Optional
from app.models.inputs import Features
from app.models.outputs import SignalType, MarketRegime
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ConfidenceScorer:
    """Calculate confidence in trading signals based on multiple factors."""
    
    def __init__(self):
        """Initialize confidence scorer."""
        self.indicator_weight = 0.40
        self.regime_weight = 0.30
        self.historical_weight = 0.20
        self.market_weight = 0.10
    
    def calculate(
        self,
        features: Features,
        signal_type: SignalType,
        signal_strength: float,
        regime: MarketRegime,
        regime_confidence: float
    ) -> float:
        """Calculate overall confidence (0.0-1.0).
        
        Formula:
        confidence = (
            0.40 * indicator_agreement +
            0.30 * regime_confidence +
            0.20 * historical_success_rate +
            0.10 * market_condition_favorability
        )
        
        Args:
            features: Technical indicators from Phase 2
            signal_type: Type of signal (LONG/SHORT/HOLD/NO_TRADE)
            signal_strength: Base signal strength (0.0-1.0)
            regime: Current market regime
            regime_confidence: Confidence in regime classification
            
        Returns:
            Overall confidence score (0.0-1.0)
        """
        # Return 0 for NO_TRADE/HOLD signals
        if signal_type in [SignalType.NO_TRADE, SignalType.HOLD]:
            return 0.0
        
        # Calculate individual components
        indicator_agreement = self._calculate_indicator_agreement(features, signal_type)
        market_favorability = self._calculate_market_favorability(features)
        historical_rate = signal_strength  # Use signal strength as proxy for historical success
        
        # Weighted sum
        confidence = (
            self.indicator_weight * indicator_agreement +
            self.regime_weight * regime_confidence +
            self.historical_weight * historical_rate +
            self.market_weight * market_favorability
        )
        
        # Clamp to [0.0, 1.0]
        confidence = max(0.0, min(1.0, confidence))
        
        logger.debug(
            "confidence_calculated",
            signal_type=signal_type.value,
            confidence=confidence,
            indicator_agreement=indicator_agreement,
            regime_confidence=regime_confidence,
            market_favorability=market_favorability
        )
        
        return confidence
    
    def _calculate_indicator_agreement(
        self,
        features: Features,
        signal_type: SignalType
    ) -> float:
        """Calculate % of indicators agreeing with signal.
        
        Args:
            features: Technical indicators
            signal_type: Type of signal (LONG/SHORT)
            
        Returns:
            Agreement score (0.0-1.0)
        """
        if signal_type not in [SignalType.LONG, SignalType.SHORT]:
            return 0.0
        
        agreement_count = 0
        total_indicators = 0
        
        # RSI agreement
        if signal_type == SignalType.LONG:
            # For LONG: prefer RSI > 40 (not oversold, room to rise)
            if features.rsi_14 > 40:
                agreement_count += 1
            total_indicators += 1
        else:  # SHORT
            # For SHORT: prefer RSI < 60 (not overbought, room to fall)
            if features.rsi_14 < 60:
                agreement_count += 1
            total_indicators += 1
        
        # MACD agreement
        if signal_type == SignalType.LONG:
            # For LONG: prefer MACD > signal (bullish)
            if features.macd > features.macd_signal:
                agreement_count += 1
            total_indicators += 1
        else:  # SHORT
            # For SHORT: prefer MACD < signal (bearish)
            if features.macd < features.macd_signal:
                agreement_count += 1
            total_indicators += 1
        
        # Price position agreement
        if signal_type == SignalType.LONG:
            # For LONG: prefer price > SMA50 (above short-term trend)
            if features.close > features.sma_50:
                agreement_count += 1
            total_indicators += 1
        else:  # SHORT
            # For SHORT: prefer price < SMA50
            if features.close < features.sma_50:
                agreement_count += 1
            total_indicators += 1
        
        # ADX agreement (trend strength)
        # High ADX indicates strong directional movement
        if features.adx > 25:  # Trending
            agreement_count += 1
        total_indicators += 1
        
        # Bollinger Bands agreement
        if signal_type == SignalType.LONG:
            # For LONG: price near lower band suggests oversold
            band_range = features.bollinger_upper - features.bollinger_lower
            if band_range > 0:
                position = (features.close - features.bollinger_lower) / band_range
                if position < 0.3:  # In lower third
                    agreement_count += 1
            total_indicators += 1
        else:  # SHORT
            # For SHORT: price near upper band suggests overbought
            band_range = features.bollinger_upper - features.bollinger_lower
            if band_range > 0:
                position = (features.close - features.bollinger_lower) / band_range
                if position > 0.7:  # In upper third
                    agreement_count += 1
            total_indicators += 1
        
        # Calculate agreement ratio
        agreement_ratio = agreement_count / max(total_indicators, 1)
        
        logger.debug(
            "indicator_agreement_calculated",
            signal_type=signal_type.value,
            agreed=agreement_count,
            total=total_indicators,
            ratio=agreement_ratio
        )
        
        return agreement_ratio
    
    def _calculate_market_favorability(self, features: Features) -> float:
        """Score market conditions (volatility, liquidity).
        
        Args:
            features: Technical indicators
            
        Returns:
            Favorability score (0.0-1.0)
        """
        favorability = 0.0
        factors = 0
        
        # Normal volatility (ATR should not be extremely high)
        # Score: 1.0 if ATR is moderate, 0.5 if high, 0.0 if extremely high
        # Using relative scoring: lower ATR ratio = better
        atr_favorable = 0.5  # Default moderate score
        
        # Check volume - good liquidity
        if features.volume_24h > features.volume_sma_20 * 1.2:
            volume_favorable = 0.8
        elif features.volume_24h >= features.volume_sma_20:
            volume_favorable = 0.6
        else:
            volume_favorable = 0.3
        
        favorability += atr_favorable + volume_favorable
        factors = 2
        
        # Price not at extreme: Bollinger band position
        band_range = features.bollinger_upper - features.bollinger_lower
        if band_range > 0:
            position = (features.close - features.bollinger_lower) / band_range
            # Favor positions between 0.2 and 0.8 (middle zones)
            if 0.2 <= position <= 0.8:
                bb_favorable = 0.7
            elif 0.1 <= position < 0.9:
                bb_favorable = 0.5
            else:
                bb_favorable = 0.3
            
            favorability += bb_favorable
            factors += 1
        
        market_score = favorability / factors if factors > 0 else 0.5
        market_score = max(0.0, min(1.0, market_score))
        
        logger.debug(
            "market_favorability_calculated",
            volume_ratio=features.volume_24h / features.volume_sma_20 if features.volume_sma_20 > 0 else 0,
            favorability=market_score
        )
        
        return market_score