"""AI Advisory Engine Events.

Deterministic events for AI advisory signals and system states.
All events conform to DeterministicEvent base class.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any


class AIAdvisoryEventType(str, Enum):
    """AI advisory event types."""
    AI_ADVISORY_GENERATED = "ai_advisory_generated"
    AI_ADVISORY_SKIPPED = "ai_advisory_skipped"
    AI_MODEL_LOAD_FAILED = "ai_model_load_failed"
    AI_FEATURE_MISMATCH = "ai_feature_mismatch"
    AI_INFERENCE_ERROR = "ai_inference_error"
    AI_INFERENCE_TIMEOUT = "ai_inference_timeout"


@dataclass
class DeterministicEvent:
    """Base event for deterministic execution.
    
    Conforms to existing platform event structure.
    """
    event_id: str
    event_type: str
    sequence: int
    event_time: datetime
    source_service: str = "ai_advisory"
    payload: dict = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "sequence": self.sequence,
            "event_time": self.event_time.isoformat(),
            "source_service": self.source_service,
            "payload": self.payload or {},
        }


@dataclass
class AIAdvisoryGeneratedEvent(DeterministicEvent):
    """Generated AI advisory signal."""
    
    strategy_id: str = None
    symbol: str = None
    model_id: str = None
    model_version: str = None
    confidence_score: float = 0.0
    expected_return: float = 0.0
    risk_multiplier: float = 1.0
    allow_trade: bool = True
    reason: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "confidence_score": self.confidence_score,
            "expected_return": self.expected_return,
            "risk_multiplier": self.risk_multiplier,
            "allow_trade": self.allow_trade,
            "reason": self.reason,
        })


@dataclass
class AIAdvisorySkippedEvent(DeterministicEvent):
    """AI advisory was skipped."""
    
    strategy_id: str = None
    symbol: str = None
    reason: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "reason": self.reason,
        })


@dataclass
class AIModelLoadFailedEvent(DeterministicEvent):
    """Failed to load AI model."""
    
    strategy_id: str = None
    model_id: str = None
    error: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "strategy_id": self.strategy_id,
            "model_id": self.model_id,
            "error": self.error,
        })


@dataclass
class AIFeatureMismatchEvent(DeterministicEvent):
    """Feature hash mismatch detected."""
    
    strategy_id: str = None
    symbol: str = None
    model_id: str = None
    expected_hash: str = None
    actual_hash: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "model_id": self.model_id,
            "expected_hash": self.expected_hash,
            "actual_hash": self.actual_hash,
        })


@dataclass
class AIInferenceErrorEvent(DeterministicEvent):
    """AI inference encountered an error."""
    
    strategy_id: str = None
    symbol: str = None
    model_id: str = None
    error: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "model_id": self.model_id,
            "error": self.error,
        })


@dataclass
class AIInferenceTimeoutEvent(DeterministicEvent):
    """AI inference timed out."""
    
    strategy_id: str = None
    symbol: str = None
    model_id: str = None
    timeout_seconds: float = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "model_id": self.model_id,
            "timeout_seconds": self.timeout_seconds,
        })
