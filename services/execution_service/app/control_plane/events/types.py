"""Concrete event types for deterministic execution.

Each event type represents a state change in the system.
All events are immutable and deterministically serializable.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, Any
from uuid import UUID, uuid4

from .base import DeterministicEvent, EventType


class OrderPlacedEvent(DeterministicEvent):
    """Order placed on exchange."""
    event_type: EventType = EventType.ORDER_PLACED
    
    @staticmethod
    def create_from(order_id: str,
                   symbol: str,
                   side: str,
                   quantity: Decimal,
                   price: Decimal,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create OrderPlaced event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.ORDER_PLACED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "price": str(price)
            }
        )


class FillReceivedEvent(DeterministicEvent):
    """Fill received from exchange."""
    event_type: EventType = EventType.FILL_RECEIVED
    
    @staticmethod
    def create_from(order_id: str,
                   fill_id: str,
                   exchange: str,
                   quantity: Decimal,
                   price: Decimal,
                   fee: Decimal,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create FillReceived event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.FILL_RECEIVED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "fill_id": fill_id,
                "exchange": exchange,
                "quantity": str(quantity),
                "price": str(price),
                "fee": str(fee)
            }
        )


class RiskApprovedEvent(DeterministicEvent):
    """Risk check passed."""
    event_type: EventType = EventType.RISK_APPROVED
    
    @staticmethod
    def create_from(order_id: str,
                   risk_check_id: str,
                   sequence: int,
                   source_service: str = "risk_service") -> DeterministicEvent:
        """Create RiskApproved event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.RISK_APPROVED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "risk_check_id": risk_check_id
            }
        )


class RiskRejectedEvent(DeterministicEvent):
    """Risk check failed."""
    event_type: EventType = EventType.RISK_REJECTED
    
    @staticmethod
    def create_from(order_id: str,
                   reason: str,
                   sequence: int,
                   source_service: str = "risk_service") -> DeterministicEvent:
        """Create RiskRejected event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.RISK_REJECTED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "reason": reason
            }
        )


class LedgerEntryCreatedEvent(DeterministicEvent):
    """Ledger entry created."""
    event_type: EventType = EventType.LEDGER_ENTRY_CREATED
    
    @staticmethod
    def create_from(order_id: str,
                   fill_id: str,
                   entry_type: str,
                   amount: Decimal,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create LedgerEntryCreated event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.LEDGER_ENTRY_CREATED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "fill_id": fill_id,
                "entry_type": entry_type,
                "amount": str(amount)
            }
        )


class BalanceUpdatedEvent(DeterministicEvent):
    """Balance updated."""
    event_type: EventType = EventType.BALANCE_UPDATED
    
    @staticmethod
    def create_from(asset_balance: Decimal,
                   cash_balance: Decimal,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create BalanceUpdated event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.BALANCE_UPDATED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "asset_balance": str(asset_balance),
                "cash_balance": str(cash_balance)
            }
        )


class KillSwitchActivatedEvent(DeterministicEvent):
    """Kill-switch activated."""
    event_type: EventType = EventType.KILL_SWITCH_ACTIVATED
    
    @staticmethod
    def create_from(reason: str,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create KillSwitchActivated event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.KILL_SWITCH_ACTIVATED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "reason": reason
            }
        )


class DeterminismCheckPassedEvent(DeterministicEvent):
    """Determinism check passed."""
    event_type: EventType = EventType.DETERMINISM_CHECK_PASSED
    
    @staticmethod
    def create_from(state_hash: str,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create DeterminismCheckPassed event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.DETERMINISM_CHECK_PASSED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "state_hash": state_hash
            }
        )


class DeterminismCheckFailedEvent(DeterministicEvent):
    """Determinism check failed."""
    event_type: EventType = EventType.DETERMINISM_CHECK_FAILED
    
    @staticmethod
    def create_from(expected_hash: str,
                   actual_hash: str,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create DeterminismCheckFailed event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.DETERMINISM_CHECK_FAILED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "expected_hash": expected_hash,
                "actual_hash": actual_hash
            }
        )


class PositionOpenedEvent(DeterministicEvent):
    """Position opened."""
    event_type: EventType = EventType.POSITION_OPENED
    
    @staticmethod
    def create_from(order_id: str,
                   symbol: str,
                   side: str,
                   quantity: Decimal,
                   price: Decimal,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create PositionOpened event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.POSITION_OPENED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "price": str(price)
            }
        )


class PositionClosedEvent(DeterministicEvent):
    """Position closed."""
    event_type: EventType = EventType.POSITION_CLOSED
    
    @staticmethod
    def create_from(order_id: str,
                   symbol: str,
                   quantity: Decimal,
                   price: Decimal,
                   pnl: Decimal,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create PositionClosed event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.POSITION_CLOSED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "order_id": order_id,
                "symbol": symbol,
                "quantity": str(quantity),
                "price": str(price),
                "pnl": str(pnl)
            }
        )


class KillSwitchDeactivatedEvent(DeterministicEvent):
    """Kill-switch deactivated."""
    event_type: EventType = EventType.KILL_SWITCH_DEACTIVATED
    
    @staticmethod
    def create_from(reason: str,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create KillSwitchDeactivated event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.KILL_SWITCH_DEACTIVATED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "reason": reason
            }
        )


class SystemRecoveredEvent(DeterministicEvent):
    """System recovered from failure."""
    event_type: EventType = EventType.SYSTEM_RECOVERED
    
    @staticmethod
    def create_from(recovery_type: str,
                   details: Dict[str, Any],
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create SystemRecovered event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.SYSTEM_RECOVERED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "recovery_type": recovery_type,
                "details": details
            }
        )


class SnapshotCreatedEvent(DeterministicEvent):
    """System snapshot created."""
    event_type: EventType = EventType.SNAPSHOT_CREATED
    
    @staticmethod
    def create_from(snapshot_id: str,
                   snapshot_hash: str,
                   sequence: int,
                   source_service: str = "execution_service") -> DeterministicEvent:
        """Create SnapshotCreated event."""
        return DeterministicEvent(
            event_id=uuid4(),
            event_type=EventType.SNAPSHOT_CREATED,
            sequence=sequence,
            event_time=datetime.utcnow(),
            source_service=source_service,
            payload={
                "snapshot_id": snapshot_id,
                "snapshot_hash": snapshot_hash
            }
        )
