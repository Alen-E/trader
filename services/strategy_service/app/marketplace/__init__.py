"""Strategy Marketplace Module.

Complete strategy marketplace implementation with:
- Strategy registration and versioning
- User subscriptions
- Signal generation engine
- Risk management
- Performance tracking
- Full event emission
"""

from .marketplace_models import (
    # Enums
    SignalType,
    StrategyStatus,
    SubscriptionStatus,
    SignalOrigin,
    # Models
    StrategyParameter,
    StrategyBase,
    RiskConstraint,
    StrategyFeatures,
    StrategyState,
    UserStrategySubscription,
    StrategySignal,
    DeterminismCheckRecord,
    # Events
    StrategyRegisteredEvent,
    StrategyDeprecatedEvent,
    StrategySubscribedEvent,
    StrategyActivatedEvent,
    StrategyPausedEvent,
    StrategyStoppedEvent,
    StrategySignalGeneratedEvent,
    StrategySignalSkippedEvent,
    StrategyPerformanceUpdatedEvent,
)

from .strategy_base import StrategyInterface

from .strategy_registry import StrategyRegistry

from .risk_manager import (
    RiskManager,
    UserRiskState,
    AllocationRecord,
    PositionMetrics,
)

from .signal_engine import SignalEngine

from .user_strategies import (
    UserStrategyManager,
    SubscriptionMetrics,
)

from .marketplace_db_schema import (
    get_marketplace_schema_sql,
    get_marketplace_migration_sql,
)

__all__ = [
    # Enums
    "SignalType",
    "StrategyStatus",
    "SubscriptionStatus",
    "SignalOrigin",
    # Models
    "StrategyParameter",
    "StrategyBase",
    "RiskConstraint",
    "StrategyFeatures",
    "StrategyState",
    "UserStrategySubscription",
    "StrategySignal",
    "DeterminismCheckRecord",
    # Events
    "StrategyRegisteredEvent",
    "StrategyDeprecatedEvent",
    "StrategySubscribedEvent",
    "StrategyActivatedEvent",
    "StrategyPausedEvent",
    "StrategyStoppedEvent",
    "StrategySignalGeneratedEvent",
    "StrategySignalSkippedEvent",
    "StrategyPerformanceUpdatedEvent",
    # Classes
    "StrategyInterface",
    "StrategyRegistry",
    "RiskManager",
    "UserRiskState",
    "AllocationRecord",
    "PositionMetrics",
    "SignalEngine",
    "UserStrategyManager",
    "SubscriptionMetrics",
    # Schema
    "get_marketplace_schema_sql",
    "get_marketplace_migration_sql",
]
