"""DeterministicEvent base interface.

Every event in the system must conform to this interface for:
- Deterministic ordering
- Replayability
- Auditability
- Serialization
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict
from uuid import UUID, uuid4
import json


class EventType(str, Enum):
    """All possible event types in the system."""
    ORDER_PLACED = "ORDER_PLACED"
    FILL_RECEIVED = "FILL_RECEIVED"
    RISK_APPROVED = "RISK_APPROVED"
    RISK_REJECTED = "RISK_REJECTED"
    POSITION_OPENED = "POSITION_OPENED"
    POSITION_CLOSED = "POSITION_CLOSED"
    LEDGER_ENTRY_CREATED = "LEDGER_ENTRY_CREATED"
    BALANCE_UPDATED = "BALANCE_UPDATED"
    KILL_SWITCH_ACTIVATED = "KILL_SWITCH_ACTIVATED"
    KILL_SWITCH_DEACTIVATED = "KILL_SWITCH_DEACTIVATED"
    DETERMINISM_CHECK_PASSED = "DETERMINISM_CHECK_PASSED"
    DETERMINISM_CHECK_FAILED = "DETERMINISM_CHECK_FAILED"
    SNAPSHOT_CREATED = "SNAPSHOT_CREATED"
    SYSTEM_RECOVERED = "SYSTEM_RECOVERED"


@dataclass(frozen=True)
class DeterministicEvent(ABC):
    """Base interface for all deterministic events.
    
    Properties:
    - Immutable (frozen=True)
    - Globally sequenced
    - Deterministically serializable
    - Replayable
    """
    
    event_id: UUID
    event_type: EventType
    sequence: int
    event_time: datetime
    source_service: str
    payload: Dict[str, Any]
    
    @classmethod
    def create(cls,
               event_type: EventType,
               sequence: int,
               source_service: str,
               payload: Dict[str, Any],
               event_time: datetime = None) -> 'DeterministicEvent':
        """Create a new deterministic event.
        
        Args:
            event_type: Type of event
            sequence: Global monotonic sequence number
            source_service: Service that generated event
            payload: Event-specific data
            event_time: Event timestamp (defaults to now)
        
        Returns:
            Immutable DeterministicEvent instance
        """
        if event_time is None:
            event_time = datetime.utcnow()
        
        return cls(
            event_id=uuid4(),
            event_type=event_type,
            sequence=sequence,
            event_time=event_time,
            source_service=source_service,
            payload=payload
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to canonical dictionary format.
        
        Used for deterministic serialization.
        Order matters for hashing!
        """
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type.value,
            "sequence": self.sequence,
            "event_time": self.event_time.isoformat(),
            "source_service": self.source_service,
            "payload": self.payload
        }
    
    def to_json(self) -> str:
        """Convert event to canonical JSON (deterministic).
        
        Uses sorted keys to ensure consistent serialization.
        """
        return json.dumps(self.to_dict(), sort_keys=True, separators=(',', ':'))
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DeterministicEvent':
        """Reconstruct event from dictionary."""
        return cls(
            event_id=UUID(data["event_id"]),
            event_type=EventType(data["event_type"]),
            sequence=data["sequence"],
            event_time=datetime.fromisoformat(data["event_time"]),
            source_service=data["source_service"],
            payload=data["payload"]
        )
    
    def ordering_key(self) -> tuple:
        """Get deterministic ordering key.
        
        Ordering:
        1. sequence (global monotonic)
        2. event_time (informational)
        3. event_id (UUID for uniqueness)
        
        This ensures deterministic ordering regardless of arrival time.
        """
        return (self.sequence, self.event_time.timestamp(), str(self.event_id))
    
    def __lt__(self, other: 'DeterministicEvent') -> bool:
        """Deterministic less-than comparison."""
        return self.ordering_key() < other.ordering_key()
    
    def __eq__(self, other: 'DeterministicEvent') -> bool:
        """Events are equal if their canonical JSON matches."""
        if not isinstance(other, DeterministicEvent):
            return False
        return self.to_json() == other.to_json()
    
    def __hash__(self) -> int:
        """Hash based on canonical JSON."""
        return hash(self.to_json())
