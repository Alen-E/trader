"""Advisory Output Contract - Immutable advisory signal object."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class AdvisoryAction(str, Enum):
    """AI advisory action on trade."""
    ALLOW = "allow"              # Allow trade
    ALLOW_REDUCED = "allow_reduced"  # Allow but reduce position size
    NEUTRAL = "neutral"          # No opinion (default on error)
    WARN = "warn"                # Warn but don't block
    BLOCK = "block"              # Block trade


@dataclass(frozen=True)
class AIAdvisorySignal:
    """
    Immutable AI advisory signal.
    
    Cannot be mutated after creation.
    Represents AI's read-only advisory on a potential trade.
    """
    
    # Identification
    signal_id: str
    timestamp: datetime
    strategy_id: str
    symbol: str
    
    # Model metadata
    model_id: str
    model_version: str
    feature_hash: str
    
    # Advisory scores
    confidence_score: float  # 0.0 - 1.0
    expected_return: float   # Percent return
    risk_score: float        # 0.0 - 1.0 (higher is riskier)
    risk_multiplier: float   # Factor to apply to position sizing
    
    # Action
    action: AdvisoryAction
    reason: str
    
    # Derived from confidence and model
    quality_flag: bool = True  # Whether to trust this signal
    
    def __post_init__(self):
        """Validate advisory signal."""
        assert 0.0 <= self.confidence_score <= 1.0, "confidence_score must be 0-1"
        assert 0.0 <= self.risk_score <= 1.0, "risk_score must be 0-1"
        assert self.risk_multiplier >= 0.0, "risk_multiplier must be >= 0"
    
    def is_trade_allowed(self) -> bool:
        """Check if trade is allowed by AI."""
        return self.action in [AdvisoryAction.ALLOW, AdvisoryAction.ALLOW_REDUCED]
    
    def should_reduce_size(self) -> bool:
        """Check if position should be reduced."""
        return self.action == AdvisoryAction.ALLOW_REDUCED
    
    def is_neutral(self) -> bool:
        """Check if advisory is neutral (error case)."""
        return self.action == AdvisoryAction.NEUTRAL
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "signal_id": self.signal_id,
            "timestamp": self.timestamp.isoformat(),
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "feature_hash": self.feature_hash,
            "confidence_score": self.confidence_score,
            "expected_return": self.expected_return,
            "risk_score": self.risk_score,
            "risk_multiplier": self.risk_multiplier,
            "action": self.action.value,
            "reason": self.reason,
            "quality_flag": self.quality_flag,
        }
    
    def __hash__(self):
        """Make hashable for caching."""
        return hash((self.signal_id, self.timestamp, self.strategy_id, self.symbol))
    
    def __eq__(self, other):
        """Compare signals."""
        if not isinstance(other, AIAdvisorySignal):
            return False
        return self.signal_id == other.signal_id
