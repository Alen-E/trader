"""
Base EventStore Interface and Core Data Types.
Production-grade event persistence for event-driven trading datasets.
"""

import asyncpg
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID
import json


class EventType(str, Enum):
    """Domain event types for trading system."""
    MARKET_DATA = "market_data"
    INDICATOR_SNAPSHOT = "indicator_snapshot"
    STRATEGY_SIGNAL = "strategy_signal"
    ORDER_CREATED = "order_created"
    ORDER_FILLED = "order_filled"
    ORDER_CANCELLED = "order_cancelled"
    EXECUTION = "execution"
    RISK_UPDATE = "risk_update"
    POSITION_UPDATE = "position_update"
    REWARD_CALCULATED = "reward_calculated"


@dataclass
class DomainEvent:
    """Base domain event for append-only event store."""
    
    event_id: UUID
    event_type: EventType
    aggregate_id: str  # Symbol or order ID
    timestamp: datetime
    schema_version: int = 1
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for storage."""
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type.value,
            "aggregate_id": self.aggregate_id,
            "timestamp": self.timestamp.isoformat(),
            "schema_version": self.schema_version,
            "data": self.data,
            "metadata": self.metadata,
        }
    
    def to_json(self) -> str:
        """Serialize to JSON."""
        return json.dumps(self.to_dict())


@dataclass
class EventQuery:
    """Query builder for event store."""
    
    aggregate_id: Optional[str] = None
    event_type: Optional[EventType] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    limit: int = 1000
    offset: int = 0


class EventStore(ABC):
    """
    Abstract interface for event-driven persistence layer.
    
    Guarantees:
    - Append-only: events are immutable once stored
    - Deterministic replay: same input -> same output
    - Time-ordered: events maintain temporal ordering
    - Schema versioning: supports multiple event schema versions
    """
    
    @abstractmethod
    async def append_event(self, event: DomainEvent) -> None:
        """Append a single event to the store."""
        pass
    
    @abstractmethod
    async def append_events(self, events: List[DomainEvent]) -> None:
        """Batch append multiple events atomically."""
        pass
    
    @abstractmethod
    async def get_events(self, query: EventQuery) -> List[DomainEvent]:
        """Query events with time-based and symbol-based filtering."""
        pass
    
    @abstractmethod
    async def get_events_for_aggregate(self, aggregate_id: str) -> List[DomainEvent]:
        """Get all events for a specific aggregate in replay order."""
        pass
    
    @abstractmethod
    async def replay_events(self, aggregate_id: str) -> List[DomainEvent]:
        """Replay all events for an aggregate in deterministic order."""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Health check for event store connectivity."""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Clean up resources."""
        pass


class EventStoreException(Exception):
    """Base exception for event store operations."""
    pass


class EventStoreConnectionError(EventStoreException):
    """Raised when connection to event store fails."""
    pass


class EventStorePersistenceError(EventStoreException):
    """Raised when event persistence fails."""
    pass


# PostgreSQL configuration
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "TELnet@123#",
    "database": "czarTrade",
    "min_size": 5,
    "max_size": 20,
    "command_timeout": 60,
}
