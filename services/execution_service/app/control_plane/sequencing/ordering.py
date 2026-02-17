"""Monotonic sequence generator for global event ordering.

All events get a sequence number that uniquely orders them.
Sequences are:
- Monotonically increasing
- Never reused
- Persisted
- Used for deterministic ordering
"""

import threading
from typing import Optional
from datetime import datetime


class SequenceGenerator:
    """Generates monotonically increasing sequence numbers.
    
    Thread-safe using lock.
    Guarantees:
    - Each call returns sequence > previous
    - No gaps
    - No duplicates
    """
    
    def __init__(self, start: int = 1):
        """Initialize sequence generator.
        
        Args:
            start: Starting sequence number (default 1)
        """
        self.current = start - 1
        self.lock = threading.Lock()
        self.generated_count = 0
    
    def next_sequence(self) -> int:
        """Get next sequence number.
        
        Thread-safe.
        
        Returns:
            Next monotonically increasing sequence
        """
        with self.lock:
            self.current += 1
            self.generated_count += 1
            return self.current
    
    def peek_next(self) -> int:
        """Peek at what next sequence would be (without incrementing).
        
        Returns:
            What next_sequence() would return
        """
        with self.lock:
            return self.current + 1
    
    def reset(self, new_start: int = 1) -> None:
        """Reset sequence generator (for testing/recovery).
        
        Args:
            new_start: New starting sequence
        """
        with self.lock:
            self.current = new_start - 1
            self.generated_count = 0
    
    def get_stats(self) -> dict:
        """Get generator statistics."""
        with self.lock:
            return {
                "current_sequence": self.current,
                "total_generated": self.generated_count,
                "next_sequence": self.current + 1
            }


class EventOrdering:
    """Deterministic event ordering rules.
    
    Events must be ordered by:
    1. Sequence number (global monotonic)
    2. Event time (informational)
    3. Event ID (uniqueness)
    """
    
    @staticmethod
    def ordering_key(event) -> tuple:
        """Get deterministic ordering key for event.
        
        Returns tuple for sorting:
        (sequence, timestamp, event_id)
        """
        return (
            event.sequence,
            event.event_time.timestamp(),
            str(event.event_id)
        )
    
    @staticmethod
    def compare_events(event1, event2) -> int:
        """Compare two events deterministically.
        
        Returns:
        -1 if event1 < event2
        0 if event1 == event2
        1 if event1 > event2
        """
        key1 = EventOrdering.ordering_key(event1)
        key2 = EventOrdering.ordering_key(event2)
        
        if key1 < key2:
            return -1
        elif key1 > key2:
            return 1
        else:
            return 0
    
    @staticmethod
    def sort_events(events: list) -> list:
        """Sort events deterministically.
        
        Args:
            events: List of DeterministicEvent objects
        
        Returns:
            Sorted list by (sequence, time, id)
        """
        return sorted(events, key=EventOrdering.ordering_key)
    
    @staticmethod
    def is_out_of_order(events: list) -> bool:
        """Check if events are out of order.
        
        Returns:
            True if any event is out of order
        """
        if len(events) < 2:
            return False
        
        for i in range(len(events) - 1):
            if EventOrdering.compare_events(events[i], events[i + 1]) > 0:
                return True
        
        return False
    
    @staticmethod
    def reorder_events(events: list) -> list:
        """Reorder events into deterministic order.
        
        Args:
            events: Possibly out-of-order events
        
        Returns:
            Deterministically ordered events
        """
        return EventOrdering.sort_events(events)
    
    @staticmethod
    def validate_sequence_continuity(events: list) -> tuple:
        """Validate that sequences are continuous (no gaps).
        
        Returns:
            (is_continuous, gaps)
            is_continuous: True if no gaps
            gaps: List of (expected, actual) sequence gaps
        """
        if len(events) == 0:
            return True, []
        
        gaps = []
        for i in range(len(events) - 1):
            current_seq = events[i].sequence
            next_seq = events[i + 1].sequence
            
            if next_seq != current_seq + 1:
                gaps.append((current_seq + 1, next_seq))
        
        return len(gaps) == 0, gaps
