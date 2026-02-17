"""Event system for deterministic execution.

Provides:
- DeterministicEvent base class
- Event types (OrderPlaced, FillReceived, etc.)
- Canonical JSON serialization
"""

from .base import DeterministicEvent, EventType
from .types import (
    OrderPlacedEvent,
    FillReceivedEvent,
    RiskApprovedEvent,
    RiskRejectedEvent,
    PositionOpenedEvent,
    PositionClosedEvent,
    LedgerEntryCreatedEvent,
    BalanceUpdatedEvent,
    KillSwitchActivatedEvent,
    KillSwitchDeactivatedEvent,
    DeterminismCheckPassedEvent,
    DeterminismCheckFailedEvent,
    SnapshotCreatedEvent,
    SystemRecoveredEvent,
)

__all__ = [
    "DeterministicEvent",
    "EventType",
    "OrderPlacedEvent",
    "FillReceivedEvent",
    "RiskApprovedEvent",
    "RiskRejectedEvent",
    "PositionOpenedEvent",
    "PositionClosedEvent",
    "LedgerEntryCreatedEvent",
    "BalanceUpdatedEvent",
    "KillSwitchActivatedEvent",
    "KillSwitchDeactivatedEvent",
    "DeterminismCheckPassedEvent",
    "DeterminismCheckFailedEvent",
    "SnapshotCreatedEvent",
    "SystemRecoveredEvent",
]
