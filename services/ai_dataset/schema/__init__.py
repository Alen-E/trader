"""
AI Dataset Schema Package.
Production-grade event persistence and feature schema for event-driven trading datasets.
"""

from .base import (
    EventType,
    DomainEvent,
    EventQuery,
    EventStore,
    EventStoreException,
    EventStoreConnectionError,
    EventStorePersistenceError,
    DB_CONFIG,
)

from .version import (
    SchemaVersion,
    SchemaMetadata,
    VersionManager,
    SCHEMA_METADATA,
)

from .market_features import (
    OHLCV,
    MarketFeatures,
    TickData,
    MARKET_MICROSTRUCTURE_FIELDS,
)

from .position_features import (
    PositionSide,
    Position,
    PortfolioState,
    PositionUpdate,
)

from .risk_features import (
    ValueAtRisk,
    GreekMetrics,
    DrawdownMetrics,
    ConcentrationRisk,
    RiskSnapshot,
)

from .execution_features import (
    OrderSide,
    OrderType,
    OrderStatus,
    OrderFill,
    Order,
    ExecutionMetrics,
    Execution,
)

from .reward_schema import (
    RewardType,
    ReturnMetrics,
    RiskAdjustedReturns,
    RewardSignal,
    EpisodeReward,
    REWARD_PRESETS,
)

from .labels import (
    LabelType,
    PriceDirection,
    TrendLabel,
    VolatilityRegime,
    ExecutionQuality,
    Label,
    LabeledDataPoint,
    LabelSet,
    create_price_direction_label,
    create_trade_outcome_label,
    create_execution_quality_label,
)

from .dataset_row import (
    DatasetRow,
    DatasetBatch,
    DATASET_CONFIG,
)

__all__ = [
    # Base
    "EventType",
    "DomainEvent",
    "EventQuery",
    "EventStore",
    "EventStoreException",
    "EventStoreConnectionError",
    "EventStorePersistenceError",
    "DB_CONFIG",
    
    # Version
    "SchemaVersion",
    "SchemaMetadata",
    "VersionManager",
    "SCHEMA_METADATA",
    
    # Market
    "OHLCV",
    "MarketFeatures",
    "TickData",
    "MARKET_MICROSTRUCTURE_FIELDS",
    
    # Position
    "PositionSide",
    "Position",
    "PortfolioState",
    "PositionUpdate",
    
    # Risk
    "ValueAtRisk",
    "GreekMetrics",
    "DrawdownMetrics",
    "ConcentrationRisk",
    "RiskSnapshot",
    
    # Execution
    "OrderSide",
    "OrderType",
    "OrderStatus",
    "OrderFill",
    "Order",
    "ExecutionMetrics",
    "Execution",
    
    # Reward
    "RewardType",
    "ReturnMetrics",
    "RiskAdjustedReturns",
    "RewardSignal",
    "EpisodeReward",
    "REWARD_PRESETS",
    
    # Labels
    "LabelType",
    "PriceDirection",
    "TrendLabel",
    "VolatilityRegime",
    "ExecutionQuality",
    "Label",
    "LabeledDataPoint",
    "LabelSet",
    "create_price_direction_label",
    "create_trade_outcome_label",
    "create_execution_quality_label",
    
    # Dataset
    "DatasetRow",
    "DatasetBatch",
    "DATASET_CONFIG",
]

__version__ = "1.0.0"
