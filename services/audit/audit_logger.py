"""Immutable audit logging."""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import uuid4

from observability.logging import get_logger


logger = get_logger(__name__)


class AuditEventType(str, Enum):
    """Types of audit events."""

    STRATEGY_CREATED = "strategy_created"
    STRATEGY_ACTIVATED = "strategy_activated"
    STRATEGY_DEACTIVATED = "strategy_deactivated"
    ORDER_PLACED = "order_placed"
    ORDER_REJECTED = "order_rejected"
    ORDER_CANCELLED = "order_cancelled"
    TRADE_EXECUTED = "trade_executed"
    RISK_OVERRIDE = "risk_override"
    KILL_SWITCH_ACTIVATED = "kill_switch_activated"
    KILL_SWITCH_DEACTIVATED = "kill_switch_deactivated"
    ADMIN_ACTION = "admin_action"
    CONFIG_CHANGED = "config_changed"
    USER_LOGIN = "user_login"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_REJECTED = "approval_rejected"


@dataclass(frozen=True)
class AuditEvent:
    """Immutable audit event."""

    event_id: str = field(default_factory=lambda: str(uuid4()))
    event_type: AuditEventType = AuditEventType.ADMIN_ACTION
    timestamp: datetime = field(default_factory=datetime.utcnow)
    user_id: str = ""
    subject: str = ""
    action: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    result: str = "success"
    trace_id: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary.

        Returns:
            Dictionary representation.
        """
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "user_id": self.user_id,
            "subject": self.subject,
            "action": self.action,
            "details": self.details,
            "result": self.result,
            "trace_id": self.trace_id,
        }


class AuditLogger:
    """Audit logger for tracking critical events."""

    def __init__(self):
        """Initialize audit logger."""
        self.events: list = []

    def log_event(
        self,
        event_type: AuditEventType,
        user_id: str,
        subject: str,
        action: str,
        details: Dict[str, Any] = None,
        result: str = "success",
        trace_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log an audit event.

        Args:
            event_type: Type of event.
            user_id: User performing action.
            subject: Subject of action (e.g., strategy_id, order_id).
            action: Action description.
            details: Additional details.
            result: Result of action.
            trace_id: Trace ID for correlation.

        Returns:
            Logged AuditEvent.
        """
        event = AuditEvent(
            event_type=event_type,
            user_id=user_id,
            subject=subject,
            action=action,
            details=details or {},
            result=result,
            trace_id=trace_id,
        )
        self.events.append(event)

        # Log to structured logger
        logger.info(
            f"Audit: {event_type.value}",
            context={
                "event_id": event.event_id,
                "event_type": event_type.value,
                "user_id": user_id,
                "subject": subject,
                "action": action,
                "result": result,
                "details": event.details,
            },
        )

        return event

    def log_order_placed(
        self,
        user_id: str,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        trace_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log order placement.

        Args:
            user_id: User placing order.
            order_id: Order ID.
            symbol: Trading symbol.
            side: Order side.
            quantity: Order quantity.
            price: Order price.
            trace_id: Trace ID.

        Returns:
            AuditEvent.
        """
        return self.log_event(
            event_type=AuditEventType.ORDER_PLACED,
            user_id=user_id,
            subject=order_id,
            action="Order placed",
            details={
                "symbol": symbol,
                "side": side,
                "quantity": quantity,
                "price": price,
            },
            trace_id=trace_id,
        )

    def log_trade_executed(
        self,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        executed_price: float,
        fee: float,
        trace_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log trade execution.

        Args:
            order_id: Order ID.
            symbol: Trading symbol.
            side: Trade side.
            quantity: Executed quantity.
            executed_price: Execution price.
            fee: Trading fee.
            trace_id: Trace ID.

        Returns:
            AuditEvent.
        """
        return self.log_event(
            event_type=AuditEventType.TRADE_EXECUTED,
            user_id="system",
            subject=order_id,
            action="Trade executed",
            details={
                "symbol": symbol,
                "side": side,
                "quantity": quantity,
                "executed_price": executed_price,
                "fee": fee,
            },
            trace_id=trace_id,
        )

    def log_kill_switch_activated(
        self,
        triggered_by: str,
        reason: str,
        force_close: bool = False,
        trace_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log kill switch activation.

        Args:
            triggered_by: User or system that triggered.
            reason: Reason for activation.
            force_close: Whether positions will be force closed.
            trace_id: Trace ID.

        Returns:
            AuditEvent.
        """
        return self.log_event(
            event_type=AuditEventType.KILL_SWITCH_ACTIVATED,
            user_id=triggered_by,
            subject="system",
            action="Kill switch activated",
            details={
                "reason": reason,
                "force_close": force_close,
            },
            trace_id=trace_id,
        )

    def get_events(self) -> list:
        """Get all audit events.

        Returns:
            List of AuditEvent objects.
        """
        return self.events

    def get_events_for_user(self, user_id: str) -> list:
        """Get audit events for a user.

        Args:
            user_id: User ID.

        Returns:
            List of AuditEvent objects.
        """
        return [e for e in self.events if e.user_id == user_id]

    def get_events_by_type(self, event_type: AuditEventType) -> list:
        """Get audit events of a specific type.

        Args:
            event_type: Event type.

        Returns:
            List of AuditEvent objects.
        """
        return [e for e in self.events if e.event_type == event_type]
