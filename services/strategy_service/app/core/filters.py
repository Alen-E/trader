"""Safety filtering system for trade signal validation."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from app.models.outputs import SignalType, MarketRegime
from app.models.inputs import Features
from app.config import FilterConfig
from app.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FilterResult:
    """Result of a safety filter check.
    
    Attributes:
        passed: Whether the filter check passed
        reason: Optional rejection reason
        cooldown_until: Optional cooldown expiry timestamp
    """
    passed: bool
    reason: Optional[str] = None
    cooldown_until: Optional[datetime] = None


class SafetyFilters:
    """Multi-layer safety filtering system for preventing unsafe trades."""
    
    def __init__(self, config: FilterConfig, state_manager):
        """Initialize safety filters.
        
        Args:
            config: Filter configuration
            state_manager: State manager for accessing signal history
        """
        self.config = config
        self.state = state_manager
    
    def apply_all(
        self,
        signal_type: SignalType,
        confidence: float,
        regime: MarketRegime,
        features: Features,
        timestamp: datetime
    ) -> tuple[bool, list[str], Optional[datetime]]:
        """Apply all safety filters in sequence.
        
        Filters are applied in order, and execution stops at first failure.
        
        Args:
            signal_type: Type of signal (LONG/SHORT/HOLD/NO_TRADE)
            confidence: Confidence score (0.0-1.0)
            regime: Current market regime
            features: Technical indicators
            timestamp: Current timestamp
            
        Returns:
            Tuple of (all_passed: bool, rejection_reasons: list[str], cooldown_until: Optional[datetime])
        
        Filter Sequence:
        1. Data quality filter
        2. Confidence threshold filter
        3. Regime compatibility filter
        4. Overtrading filter
        5. Volatility spike filter
        6. Cooldown filter
        """
        rejection_reasons = []
        cooldown_until = None
        
        # Filter 1: Data quality check
        quality_result = self._check_data_quality(features)
        if not quality_result.passed:
            rejection_reasons.append(quality_result.reason)
            logger.warning("filter_rejected_data_quality", reason=quality_result.reason)
            return False, rejection_reasons, None
        
        # Filter 2: Confidence threshold
        confidence_result = self._check_confidence_threshold(signal_type, confidence)
        if not confidence_result.passed:
            rejection_reasons.append(confidence_result.reason)
            logger.warning("filter_rejected_confidence", reason=confidence_result.reason)
            return False, rejection_reasons, None
        
        # Filter 3: Regime compatibility
        regime_result = self._check_regime_compatibility(signal_type, regime)
        if not regime_result.passed:
            rejection_reasons.append(regime_result.reason)
            logger.warning("filter_rejected_regime", reason=regime_result.reason)
            return False, rejection_reasons, None
        
        # Filter 4: Overtrading limits
        overtrading_result = self._check_overtrading(timestamp)
        if not overtrading_result.passed:
            rejection_reasons.append(overtrading_result.reason)
            logger.warning("filter_rejected_overtrading", reason=overtrading_result.reason)
            return False, rejection_reasons, None
        
        # Filter 5: Volatility spike detection
        volatility_result = self._check_volatility_spike(features)
        if not volatility_result.passed:
            rejection_reasons.append(volatility_result.reason)
            logger.warning("filter_rejected_volatility", reason=volatility_result.reason)
            return False, rejection_reasons, None
        
        # Filter 6: Cooldown check
        cooldown_result = self._check_cooldown(timestamp)
        if not cooldown_result.passed:
            rejection_reasons.append(cooldown_result.reason)
            cooldown_until = cooldown_result.cooldown_until
            logger.warning("filter_rejected_cooldown", reason=cooldown_result.reason)
            return False, rejection_reasons, cooldown_until
        
        logger.debug("all_filters_passed", timestamp=timestamp)
        return True, [], None
    
    def _check_data_quality(self, features: Features) -> FilterResult:
        """Check that all required features are present and valid.
        
        Args:
            features: Technical indicators
            
        Returns:
            FilterResult indicating pass/fail
        """
        # Check that ATR is positive
        if features.atr_14 <= 0:
            return FilterResult(False, "Invalid ATR value")
        
        # Check that OHLC are valid
        if not (features.low <= features.close <= features.high and
                features.low <= features.open <= features.high):
            return FilterResult(False, "Invalid OHLC values")
        
        # Check that moving averages are positive
        if features.sma_50 <= 0 or features.sma_200 <= 0 or features.ema_20 <= 0:
            return FilterResult(False, "Invalid moving averages")
        
        # Check that volume is non-negative
        if features.volume_24h < 0 or features.volume_sma_20 < 0:
            return FilterResult(False, "Invalid volume values")
        
        return FilterResult(True)
    
    def _check_confidence_threshold(self, signal_type: SignalType, confidence: float) -> FilterResult:
        """Check confidence is above minimum threshold.
        
        Args:
            signal_type: Type of signal
            confidence: Confidence score
            
        Returns:
            FilterResult indicating pass/fail
        """
        # NO_TRADE and HOLD are always rejected
        if signal_type in [SignalType.NO_TRADE, SignalType.HOLD]:
            return FilterResult(False, f"Signal type {signal_type.value} blocked")
        
        # Check minimum confidence for entries
        min_confidence = 0.5
        if confidence < min_confidence:
            return FilterResult(
                False,
                f"Confidence too low: {confidence:.2f} < {min_confidence}"
            )
        
        return FilterResult(True)
    
    def _check_regime_compatibility(
        self,
        signal_type: SignalType,
        regime: MarketRegime
    ) -> FilterResult:
        """Check if signal type is allowed in current regime.
        
        Blocked combinations:
        - Any entry (LONG/SHORT) in VOLATILE_UNCERTAIN
        - Any entry (LONG/SHORT) in LOW_LIQUIDITY
        - Any entry (LONG/SHORT) in UNDEFINED
        
        Args:
            signal_type: Type of signal
            regime: Current market regime
            
        Returns:
            FilterResult indicating pass/fail
        """
        # Only block entries in dangerous regimes
        if signal_type in [SignalType.LONG, SignalType.SHORT]:
            if regime in [
                MarketRegime.VOLATILE_UNCERTAIN,
                MarketRegime.LOW_LIQUIDITY,
                MarketRegime.UNDEFINED
            ]:
                return FilterResult(
                    False,
                    f"Entry blocked in {regime.value} regime"
                )
        
        return FilterResult(True)
    
    def _check_overtrading(self, timestamp: datetime) -> FilterResult:
        """Check overtrading limits.
        
        Limits:
        - Max 20 signals per day
        - Max 4 signals per hour
        - Min 15 minutes between signals
        
        Args:
            timestamp: Current timestamp
            
        Returns:
            FilterResult indicating pass/fail
        """
        signal_history = self.state.get_signal_history(
            lookback=timedelta(days=1)
        )
        
        # Count signals in last 24 hours
        daily_count = len([
            s for s in signal_history
            if s.timestamp > timestamp - timedelta(days=1) and
            s.signal_type in [SignalType.LONG, SignalType.SHORT]
        ])
        
        if daily_count >= self.config.max_signals_per_day:
            return FilterResult(
                False,
                f"Daily limit reached ({daily_count}/{self.config.max_signals_per_day})"
            )
        
        # Count signals in last hour
        hourly_count = len([
            s for s in signal_history
            if s.timestamp > timestamp - timedelta(hours=1) and
            s.signal_type in [SignalType.LONG, SignalType.SHORT]
        ])
        
        if hourly_count >= self.config.max_signals_per_hour:
            return FilterResult(
                False,
                f"Hourly limit reached ({hourly_count}/{self.config.max_signals_per_hour})"
            )
        
        # Check minimum time between signals
        if signal_history:
            last_signal = max(signal_history, key=lambda s: s.timestamp)
            time_since_last = timestamp - last_signal.timestamp
            min_duration = timedelta(minutes=self.config.min_minutes_between_signals)
            
            if time_since_last < min_duration:
                remaining = (min_duration - time_since_last).total_seconds()
                return FilterResult(
                    False,
                    f"Too soon after last signal ({remaining:.0f}s remaining)"
                )
        
        return FilterResult(True)
    
    def _check_volatility_spike(self, features: Features) -> FilterResult:
        """Check for abnormal volatility spikes.
        
        Block trade if:
        - Current ATR > 2.0x rolling average ATR
        
        Args:
            features: Technical indicators
            
        Returns:
            FilterResult indicating pass/fail
        """
        avg_atr = self.state.get_average_atr(lookback_hours=24)
        
        if avg_atr and avg_atr > 0:
            atr_ratio = features.atr_14 / avg_atr
            spike_threshold = self.config.volatility_spike_threshold
            
            if atr_ratio > spike_threshold:
                return FilterResult(
                    False,
                    f"Volatility spike detected (ATR ratio: {atr_ratio:.2f}x)"
                )
        
        return FilterResult(True)
    
    def _check_cooldown(self, timestamp: datetime) -> FilterResult:
        """Check if any active cooldowns prevent new signals.
        
        Cooldowns track:
        - Post-loss cooldown (30 min after stop-loss)
        - Whipsaw cooldown (2 hours after rapid reversals)
        - Consecutive loss cooldown (1 hour after 3 losses)
        
        Args:
            timestamp: Current timestamp
            
        Returns:
            FilterResult with optional cooldown_until timestamp
        """
        cooldown_until = self.state.get_active_cooldown()
        
        if cooldown_until and timestamp < cooldown_until:
            remaining = (cooldown_until - timestamp).total_seconds()
            return FilterResult(
                False,
                f"Cooldown active ({remaining:.0f}s remaining)",
                cooldown_until=cooldown_until
            )
        
        return FilterResult(True)