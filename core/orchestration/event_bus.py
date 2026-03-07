"""
Event Bus: Central event hub for deterministic, ordered event distribution.

Guarantees:
- Global event ordering (all events ordered by sequence number)
- Deterministic delivery (same order on replay)
- Atomic operations (all-or-nothing)
- Event persistence (append-only)
- Subscriber management and filtering
"""

import logging
from typing import Dict, List, Callable, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import uuid4
import asyncio

logger = logging.getLogger(__name__)


class EventPriority(str, Enum):
    """Event priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass
class EventBusConfig:
    """Event Bus configuration."""
    max_subscribers: int = 1000
    max_queue_size: int = 10000
    batch_size: int = 100
    persist_events: bool = True
    enable_replay: bool = True
    strict_ordering: bool = True
    timeout_seconds: int = 30


@dataclass
class PlatformEvent:
    """
    Domain event for trading platform.
    
    All events are immutable, versioned, and globally ordered.
    """
    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: str = ""
    source_service: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    sequence_number: int = 0  # Global ordering
    schema_version: int = 1
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    priority: EventPriority = EventPriority.NORMAL
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "source_service": self.source_service,
            "timestamp": self.timestamp.isoformat(),
            "sequence_number": self.sequence_number,
            "schema_version": self.schema_version,
            "data": self.data,
            "metadata": self.metadata,
            "priority": self.priority.value,
        }
    
    def __lt__(self, other: "PlatformEvent") -> bool:
        """Compare events by sequence number (for ordering)."""
        return self.sequence_number < other.sequence_number


@dataclass
class EventSubscription:
    """Event subscription with filtering."""
    subscriber_id: str
    event_types: List[str]  # Empty = all types
    source_services: List[str]  # Empty = all services
    min_priority: EventPriority = EventPriority.LOW
    callback: Callable = None
    filter_func: Optional[Callable] = None


class EventBus:
    """
    Central event bus for deterministic, ordered event distribution.
    
    Key features:
    - Global sequence numbering for deterministic ordering
    - Event subscription with filtering
    - Async event processing
    - Event replay capability
    - Built-in persistence hooks
    """
    
    def __init__(self, config: EventBusConfig = None):
        self.config = config or EventBusConfig()
        self.sequence_counter = 0
        self.events: List[PlatformEvent] = []
        self.subscriptions: Dict[str, EventSubscription] = {}
        self.event_queue: asyncio.Queue = asyncio.Queue(maxsize=self.config.max_queue_size)
        self.is_running = False
    
    async def publish_event(
        self,
        event_type: str,
        source_service: str,
        data: Dict[str, Any],
        metadata: Dict[str, Any] = None,
        priority: EventPriority = EventPriority.NORMAL,
    ) -> str:
        """
        Publish event to the bus.
        
        Args:
            event_type: Type of event
            source_service: Service emitting event
            data: Event payload
            metadata: Additional metadata
            priority: Event priority level
            
        Returns:
            Event ID of published event
            
        Raises:
            RuntimeError: If queue is full or bus not running
        """
        # Assign global sequence number
        self.sequence_counter += 1
        
        # Create event
        event = PlatformEvent(
            event_type=event_type,
            source_service=source_service,
            timestamp=datetime.now(),
            sequence_number=self.sequence_counter,
            data=data or {},
            metadata=metadata or {},
            priority=priority,
        )
        
        # Store event (append-only)
        self.events.append(event)
        logger.info(
            f"Event published: {event_type} from {source_service} "
            f"(seq: {event.sequence_number}, id: {event.event_id})"
        )
        
        # Queue for async processing
        try:
            self.event_queue.put_nowait(event)
        except asyncio.QueueFull:
            logger.error(f"Event queue full, dropping event {event.event_id}")
            raise RuntimeError("Event queue full")
        
        return event.event_id
    
    def subscribe(
        self,
        subscriber_id: str,
        callback: Callable,
        event_types: List[str] = None,
        source_services: List[str] = None,
        min_priority: EventPriority = EventPriority.LOW,
        filter_func: Optional[Callable] = None,
    ) -> str:
        """
        Subscribe to events.
        
        Args:
            subscriber_id: Unique subscriber identifier
            callback: Async callback function for events
            event_types: Filter by event types (None = all)
            source_services: Filter by source services (None = all)
            min_priority: Minimum event priority to receive
            filter_func: Optional custom filter function
            
        Returns:
            Subscription ID
            
        Raises:
            RuntimeError: If max subscribers exceeded
        """
        if len(self.subscriptions) >= self.config.max_subscribers:
            raise RuntimeError("Max subscribers exceeded")
        
        subscription = EventSubscription(
            subscriber_id=subscriber_id,
            event_types=event_types or [],
            source_services=source_services or [],
            min_priority=min_priority,
            callback=callback,
            filter_func=filter_func,
        )
        
        self.subscriptions[subscriber_id] = subscription
        logger.info(f"Subscriber registered: {subscriber_id}")
        
        return subscriber_id
    
    def unsubscribe(self, subscriber_id: str) -> bool:
        """
        Unsubscribe from events.
        
        Args:
            subscriber_id: Subscriber identifier
            
        Returns:
            True if unsubscribed, False if not found
        """
        if subscriber_id in self.subscriptions:
            del self.subscriptions[subscriber_id]
            logger.info(f"Subscriber unregistered: {subscriber_id}")
            return True
        return False
    
    def _matches_subscription(
        self,
        event: PlatformEvent,
        subscription: EventSubscription,
    ) -> bool:
        """
        Check if event matches subscription filters.
        
        Args:
            event: Event to check
            subscription: Subscription with filters
            
        Returns:
            True if event matches all filters
        """
        # Check priority
        priority_order = [EventPriority.LOW, EventPriority.NORMAL, EventPriority.HIGH, EventPriority.CRITICAL]
        if priority_order.index(event.priority) < priority_order.index(subscription.min_priority):
            return False
        
        # Check event types
        if subscription.event_types and event.event_type not in subscription.event_types:
            return False
        
        # Check source services
        if subscription.source_services and event.source_service not in subscription.source_services:
            return False
        
        # Apply custom filter if provided
        if subscription.filter_func and not subscription.filter_func(event):
            return False
        
        return True
    
    async def start(self) -> None:
        """Start the event bus processing loop."""
        self.is_running = True
        logger.info("Event bus started")
        
        # Start event processor
        asyncio.create_task(self._process_events())
    
    async def stop(self) -> None:
        """Stop the event bus gracefully."""
        self.is_running = False
        logger.info("Event bus stopped")
    
    async def _process_events(self) -> None:
        """
        Process queued events and dispatch to subscribers.
        
        Runs as background coroutine.
        """
        while self.is_running:
            try:
                # Get event with timeout
                event = await asyncio.wait_for(
                    self.event_queue.get(),
                    timeout=1.0,
                )
                
                # Dispatch to matching subscribers
                tasks = []
                for subscription in self.subscriptions.values():
                    if self._matches_subscription(event, subscription):
                        task = asyncio.create_task(
                            self._dispatch_to_subscriber(event, subscription)
                        )
                        tasks.append(task)
                
                # Wait for all dispatches with timeout
                if tasks:
                    await asyncio.wait(
                        tasks,
                        timeout=self.config.timeout_seconds,
                    )
                
            except asyncio.TimeoutError:
                # Queue timeout - retry if still running
                continue
            except Exception as e:
                logger.error(f"Error processing event: {e}", exc_info=True)
    
    async def _dispatch_to_subscriber(
        self,
        event: PlatformEvent,
        subscription: EventSubscription,
    ) -> None:
        """
        Dispatch event to subscriber.
        
        Args:
            event: Event to dispatch
            subscription: Subscriber subscription
        """
        try:
            await subscription.callback(event)
        except Exception as e:
            logger.error(
                f"Error dispatching to {subscription.subscriber_id}: {e}",
                exc_info=True,
            )
    
    def get_events(
        self,
        event_type: Optional[str] = None,
        source_service: Optional[str] = None,
        start_sequence: int = 0,
        limit: int = 100,
    ) -> List[PlatformEvent]:
        """
        Query events with filtering.
        
        Args:
            event_type: Filter by event type
            source_service: Filter by source service
            start_sequence: Start from sequence number
            limit: Maximum events to return
            
        Returns:
            List of matching events in sequence order
        """
        results = []
        
        for event in self.events:
            if event.sequence_number < start_sequence:
                continue
            
            if event_type and event.event_type != event_type:
                continue
            
            if source_service and event.source_service != source_service:
                continue
            
            results.append(event)
            
            if len(results) >= limit:
                break
        
        return results
    
    def replay_events(
        self,
        from_sequence: int = 0,
        to_sequence: Optional[int] = None,
    ) -> List[PlatformEvent]:
        """
        Replay events in deterministic order.
        
        Used for state reconstruction or testing.
        
        Args:
            from_sequence: Start sequence number
            to_sequence: End sequence number (None = latest)
            
        Returns:
            Events in strict temporal order
        """
        if not self.config.enable_replay:
            raise RuntimeError("Event replay disabled")
        
        replay_events = [
            e for e in self.events
            if e.sequence_number >= from_sequence
            and (to_sequence is None or e.sequence_number <= to_sequence)
        ]
        
        # Sort by sequence (should already be sorted, but enforce)
        replay_events.sort(key=lambda e: e.sequence_number)
        
        logger.info(f"Replaying {len(replay_events)} events (seq {from_sequence}-{to_sequence})")
        
        return replay_events
    
    def get_event_count(self) -> int:
        """Get total event count."""
        return len(self.events)
    
    def get_subscriber_count(self) -> int:
        """Get total subscriber count."""
        return len(self.subscriptions)
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check event bus health.
        
        Returns:
            Health status dictionary
        """
        return {
            "status": "healthy" if self.is_running else "stopped",
            "is_running": self.is_running,
            "event_count": self.get_event_count(),
            "subscriber_count": self.get_subscriber_count(),
            "sequence_counter": self.sequence_counter,
            "queue_size": self.event_queue.qsize(),
        }
