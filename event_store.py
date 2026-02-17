"""
EventStore Interface - Production-grade event persistence layer for event-driven trading system.
Supports deterministic replay, time-based and symbol-based queries with schema versioning.
"""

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
    RISK_ALERT = "risk_alert"
    POSITION_UPDATE = "position_update"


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
        """
        Append a single event to the store.
        
        Args:
            event: Domain event to persist
            
        Raises:
            EventStoreException: If append fails
        """
        pass
    
    @abstractmethod
    async def append_events(self, events: List[DomainEvent]) -> None:
        """
        Batch append multiple events atomically.
        
        Args:
            events: List of domain events to persist
            
        Raises:
            EventStoreException: If batch append fails
        """
        pass
    
    @abstractmethod
    async def get_events(self, query: EventQuery) -> List[DomainEvent]:
        """
        Query events with time-based and symbol-based filtering.
        
        Args:
            query: EventQuery with filter criteria
            
        Returns:
            List of events matching criteria, ordered by timestamp (ascending)
        """
        pass
    
    @abstractmethod
    async def get_events_for_aggregate(self, aggregate_id: str) -> List[DomainEvent]:
        """
        Get all events for a specific aggregate (symbol or order).
        
        Args:
            aggregate_id: Symbol or order identifier
            
        Returns:
            List of events ordered by timestamp (deterministic replay order)
        """
        pass
    
    @abstractmethod
    async def get_events_by_type(self, event_type: EventType, limit: int = 1000) -> List[DomainEvent]:
        """
        Get events filtered by type.
        
        Args:
            event_type: Type of events to retrieve
            limit: Maximum number of events
            
        Returns:
            List of events of specified type
        """
        pass
    
    @abstractmethod
    async def get_events_since(self, timestamp: datetime) -> List[DomainEvent]:
        """
        Get all events since a given timestamp.
        
        Args:
            timestamp: Start time (inclusive)
            
        Returns:
            List of events from timestamp onwards
        """
        pass
    
    @abstractmethod
    async def replay_events(self, aggregate_id: str) -> List[DomainEvent]:
        """
        Replay all events for an aggregate in deterministic order.
        Used for state reconstruction.
        
        Args:
            aggregate_id: Aggregate identifier
            
        Returns:
            Events in strict temporal order for replay
        """
        pass
    
    @abstractmethod
    async def get_event_count(self, aggregate_id: Optional[str] = None) -> int:
        """
        Get total event count, optionally filtered by aggregate.
        
        Args:
            aggregate_id: Optional filter for specific aggregate
            
        Returns:
            Number of events matching criteria
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """
        Health check for event store connectivity.
        
        Returns:
            True if healthy, raises exception otherwise
        """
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


class EventStoreQueryError(EventStoreException):
    """Raised when event query fails."""
    pass
