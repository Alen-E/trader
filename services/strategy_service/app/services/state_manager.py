"""State management for signal generation pipeline."""
from collections import deque
from datetime import datetime, timedelta
from typing import Optional

from app.models.outputs import TradeIntent, SignalType
from app.utils.logging import get_logger

logger = get_logger(__name__)


class StateManager:
    """In-memory state management for signal history and metrics.
    
    Tracks:
    - Signal generation history (for overtrading filters)
    - Cooldown periods (post-loss, whipsaw, consecutive losses)
    - ATR history (for volatility detection)
    - Volume history (for liquidity assessment)
    """
    
    def __init__(
        self,
        max_history_size: int = 1000,
        max_atr_size: int = 100,
        max_volume_size: int = 100
    ):
        """Initialize state manager.
        
        Args:
            max_history_size: Maximum signals to keep in history
            max_atr_size: Maximum ATR values to keep
            max_volume_size: Maximum volume values to keep
        """
        self.signal_history: deque = deque(maxlen=max_history_size)
        self.cooldown_until: Optional[datetime] = None
        self.cooldown_reason: Optional[str] = None
        self.atr_history: deque = deque(maxlen=max_atr_size)
        self.volume_history: deque = deque(maxlen=max_volume_size)
    
    def add_signal(self, intent: TradeIntent) -> None:
        """Record a generated signal.
        
        Args:
            intent: Trade intent generated
        """
        self.signal_history.append(intent)
        logger.debug(
            "signal_recorded",
            intent_id=str(intent.intent_id),
            signal_type=intent.signal_type.value,
            timestamp=intent.timestamp
        )
    
    def get_signal_history(
        self,
        lookback: timedelta,
        signal_types: Optional[list[SignalType]] = None
    ) -> list[TradeIntent]:
        """Get recent signals within lookback period.
        
        Args:
            lookback: Time period to look back
            signal_types: Optional filter by signal types
            
        Returns:
            List of signals matching criteria, sorted by timestamp
        """
        if not self.signal_history:
            return []
        
        # Use the most recent timestamp as reference
        latest_timestamp = max(s.timestamp for s in self.signal_history)
        cutoff = latest_timestamp - lookback
        
        # Filter by time
        signals = [s for s in self.signal_history if s.timestamp > cutoff]
        
        # Filter by type if specified
        if signal_types:
            signals = [s for s in signals if s.signal_type in signal_types]
        
        # Sort by timestamp ascending
        signals.sort(key=lambda s: s.timestamp)
        
        return signals
    
    def set_cooldown(
        self,
        until: datetime,
        reason: str
    ) -> None:
        """Activate a cooldown period.
        
        Args:
            until: Timestamp when cooldown expires
            reason: Reason for cooldown (e.g., "stop_loss_hit")
        """
        self.cooldown_until = until
        self.cooldown_reason = reason
        
        logger.info(
            "cooldown_activated",
            until=until,
            reason=reason,
            duration_seconds=(until - datetime.utcnow()).total_seconds()
        )
    
    def get_active_cooldown(self) -> Optional[datetime]:
        """Get current cooldown expiry timestamp if active.
        
        Returns:
            Cooldown expiry timestamp, or None if no active cooldown
        """
        if self.cooldown_until and datetime.utcnow() < self.cooldown_until:
            return self.cooldown_until
        
        # Clear expired cooldown
        if self.cooldown_until and datetime.utcnow() >= self.cooldown_until:
            logger.debug(
                "cooldown_expired",
                reason=self.cooldown_reason
            )
            self.cooldown_until = None
            self.cooldown_reason = None
        
        return None
    
    def update_atr(
        self,
        atr: float,
        timestamp: datetime
    ) -> None:
        """Track ATR for volatility detection.
        
        Args:
            atr: Current ATR value
            timestamp: Timestamp of measurement
        """
        if atr > 0:
            self.atr_history.append((timestamp, atr))
            logger.debug("atr_recorded", atr=atr, timestamp=timestamp)
    
    def get_average_atr(
        self,
        lookback_hours: int = 24
    ) -> Optional[float]:
        """Calculate rolling average ATR over period.
        
        Args:
            lookback_hours: Number of hours to look back
            
        Returns:
            Average ATR, or None if insufficient data
        """
        if not self.atr_history:
            return None
        
        # Use the most recent timestamp as reference
        latest_timestamp = max(ts for ts, _ in self.atr_history)
        cutoff = latest_timestamp - timedelta(hours=lookback_hours)
        
        recent_atr = [
            atr for ts, atr in self.atr_history
            if ts > cutoff
        ]
        
        if not recent_atr:
            return None
        
        average = sum(recent_atr) / len(recent_atr)
        
        logger.debug(
            "atr_average_calculated",
            lookback_hours=lookback_hours,
            count=len(recent_atr),
            average=average
        )
        
        return average
    
    def update_volume(
        self,
        volume: float,
        timestamp: datetime
    ) -> None:
        """Track volume for liquidity assessment.
        
        Args:
            volume: Current volume value
            timestamp: Timestamp of measurement
        """
        if volume >= 0:
            self.volume_history.append((timestamp, volume))
            logger.debug("volume_recorded", volume=volume, timestamp=timestamp)
    
    def get_average_volume(
        self,
        lookback_hours: int = 24
    ) -> Optional[float]:
        """Calculate rolling average volume over period.
        
        Args:
            lookback_hours: Number of hours to look back
            
        Returns:
            Average volume, or None if insufficient data
        """
        if not self.volume_history:
            return None
        
        # Use the most recent timestamp as reference
        latest_timestamp = max(ts for ts, _ in self.volume_history)
        cutoff = latest_timestamp - timedelta(hours=lookback_hours)
        
        recent_volume = [
            vol for ts, vol in self.volume_history
            if ts > cutoff
        ]
        
        if not recent_volume:
            return None
        
        average = sum(recent_volume) / len(recent_volume)
        
        logger.debug(
            "volume_average_calculated",
            lookback_hours=lookback_hours,
            count=len(recent_volume),
            average=average
        )
        
        return average