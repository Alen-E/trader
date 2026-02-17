"""
Phase 8: Deterministic State Machine.

Implements event-sourced state machine with:
- Pure event application
- Deterministic replay
- State hashing for integrity verification
- Snapshot support
"""

import json
import hashlib
from dataclasses import dataclass, replace
from typing import Dict, Any, List, Optional

from app.state.base import TradingState
from app.state.reducers import get_reducer


def canonical_hash(obj: Any) -> str:
    """
    Compute canonical SHA-256 hash of an object.
    
    Uses deterministic JSON serialization:
    - sorted keys
    - compact separators
    - no whitespace
    
    This ensures identical objects hash identically across all machines/runs.
    
    Args:
        obj: Object to hash (must be JSON-serializable)
        
    Returns:
        str: Hex-encoded SHA-256 hash
    """
    json_str = json.dumps(obj, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(json_str.encode()).hexdigest()


@dataclass(frozen=True)
class StateSnapshot:
    """
    Immutable snapshot of state at a point in time.
    
    IMPORTANT: Snapshot is DERIVED from the event log, never authoritative.
    If snapshot_hash != canonical_hash(state), the event log is the source of truth.
    Rebuild state from events if snapshots diverge.
    
    Attributes:
        sequence: Event sequence number
        state_hash: Canonical hash of state
        state: Frozen TradingState
    """
    
    sequence: int
    state_hash: str
    state: TradingState

    @classmethod
    def from_state(cls, state: TradingState) -> "StateSnapshot":
        """
        Create snapshot from state.
        
        Args:
            state: TradingState to snapshot
            
        Returns:
            StateSnapshot: Immutable snapshot with hash.
        """
        state_dict = state.to_dict()
        state_hash = canonical_hash(state_dict)
        return cls(
            sequence=state.sequence,
            state_hash=state_hash,
            state=state,
        )

    def verify_integrity(self) -> bool:
        """
        Verify snapshot integrity.
        
        Returns:
            bool: True if hash matches state, False otherwise.
        """
        computed_hash = canonical_hash(self.state.to_dict())
        return computed_hash == self.state_hash

    def to_dict(self) -> Dict[str, Any]:
        """Convert snapshot to dict."""
        return {
            "sequence": self.sequence,
            "state_hash": self.state_hash,
            "state": self.state.to_dict(),
        }


class StateMachine:
    """
    Deterministic state machine for trading events.
    
    Applies events in strict order to produce deterministic state.
    All identical event sequences produce identical state hashes.
    """

    def __init__(self, initial_state: Optional[TradingState] = None):
        """
        Initialize state machine.
        
        Args:
            initial_state: Starting state (default: genesis state)
        """
        self.state = initial_state or TradingState.genesis()
        self.snapshots: Dict[int, StateSnapshot] = {}

    def apply(self, event: Dict[str, Any]) -> TradingState:
        """
        Apply single event to state.
        
        Args:
            event: Event dict with 'type' and event-specific fields.
                   Example: {"type": "ORDER_PLACED", "order_id": "123", ...}
        
        Returns:
            TradingState: New state after applying event.
            
        Raises:
            RuntimeError: If event type unknown, event malformed, or state corruption detected.
        """
        if "type" not in event:
            raise RuntimeError("Event missing 'type' field")
        
        event_type = event["type"]
        
        # Get reducer for this event type (raises if not found)
        reducer = get_reducer(event_type)
        
        # Apply reducer - will raise if event is malformed or state corruption detected
        self.state = reducer(self.state, event)
        
        return self.state

    def apply_all(self, events: List[Dict[str, Any]]) -> TradingState:
        """
        Apply ordered list of events.
        
        Each event is applied in sequence. If any event fails, state is corrupted
        and an exception is raised. The caller must handle recovery.
        
        Args:
            events: List of event dicts to apply in order.
        
        Returns:
            TradingState: Final state after all events applied.
            
        Raises:
            RuntimeError: If any event fails to apply.
        """
        for event in events:
            self.apply(event)
        
        return self.state

    def create_snapshot(self) -> StateSnapshot:
        """
        Create snapshot of current state.
        
        Snapshots can be used for faster recovery than replaying all events.
        
        Returns:
            StateSnapshot: Immutable snapshot with hash.
        """
        snapshot = StateSnapshot.from_state(self.state)
        self.snapshots[self.state.sequence] = snapshot
        return snapshot

    def verify_determinism(self, events: List[Dict[str, Any]]) -> bool:
        """
        Verify that replaying events produces identical state hash.
        
        Creates new state machine, replays all events, and compares hash
        with current state hash. Used for testing and auditing.
        
        Args:
            events: Events to replay
            
        Returns:
            bool: True if determinism verified.
        """
        # Create fresh state machine
        fresh = StateMachine(TradingState.genesis())
        
        # Replay all events
        fresh.apply_all(events)
        
        # Compare hashes
        current_hash = canonical_hash(self.state.to_dict())
        fresh_hash = canonical_hash(fresh.state.to_dict())
        
        return current_hash == fresh_hash

    def get_current_hash(self) -> str:
        """
        Get canonical hash of current state.
        
        Returns:
            str: Hex-encoded SHA-256 hash.
        """
        return canonical_hash(self.state.to_dict())

    def get_state(self) -> TradingState:
        """Get current state."""
        return self.state

    def set_state(self, state: TradingState) -> None:
        """
        Restore state from snapshot or external source.
        
        Used for recovery after crashes or when restoring from snapshot.
        
        Args:
            state: State to restore.
        """
        if state.sequence < 0:
            raise RuntimeError("Cannot restore state with negative sequence")
        
        self.state = state

    def reset(self) -> None:
        """Reset to genesis state."""
        self.state = TradingState.genesis()
        self.snapshots.clear()
