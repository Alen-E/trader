"""AI Advisory Engine - Phase 3 Online AI Advisory System.

Read-only, deterministic advisory layer for trading strategies.
"""

from .engine import AIAdvisoryEngine, AIAdvisorySignal, AdvisoryAction
from .features import FeatureSnapshot, FeatureSnapshotBuilder, FeatureValidator
from .integration import RuleSignal, CombinedSignal, RuleCombiner, StrategyAdapter
from .events import (
    AIAdvisoryEventType,
    DeterministicEvent,
    AIAdvisoryGeneratedEvent,
    AIAdvisorySkippedEvent,
    AIModelLoadFailedEvent,
    AIFeatureMismatchEvent,
    AIInferenceErrorEvent,
    AIInferenceTimeoutEvent,
)
from .configs import AdvisoryConfig
from .guards import DeterminismGuard

__all__ = [
    # Engine
    "AIAdvisoryEngine",
    "AIAdvisorySignal",
    "AdvisoryAction",
    
    # Features
    "FeatureSnapshot",
    "FeatureSnapshotBuilder",
    "FeatureValidator",
    
    # Integration
    "RuleSignal",
    "CombinedSignal",
    "RuleCombiner",
    "StrategyAdapter",
    
    # Events
    "AIAdvisoryEventType",
    "DeterministicEvent",
    "AIAdvisoryGeneratedEvent",
    "AIAdvisorySkippedEvent",
    "AIModelLoadFailedEvent",
    "AIFeatureMismatchEvent",
    "AIInferenceErrorEvent",
    "AIInferenceTimeoutEvent",
    
    # Config
    "AdvisoryConfig",
    
    # Guards
    "DeterminismGuard",
]
