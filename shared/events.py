"""
Event-Driven Architecture - Kafka-based Event Streaming

Provides:
- Event schemas for all domain events (deposits, trades, withdrawals, etc.)
- Kafka producer for publishing events
- Kafka consumer for subscribing to events
- Event handlers and processors
"""

from enum import Enum
from typing import Optional, Dict, Any, List, Callable
from datetime import datetime
from pydantic import BaseModel
from uuid import UUID
from decimal import Decimal
import json
import logging

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """All event types in the system."""
    
    # Wallet events
    DEPOSIT_INITIATED = "deposit.initiated"
    DEPOSIT_CONFIRMED = "deposit.confirmed"
    DEPOSIT_FAILED = "deposit.failed"
    WITHDRAWAL_REQUESTED = "withdrawal.requested"
    WITHDRAWAL_CONFIRMED = "withdrawal.confirmed"
    WITHDRAWAL_FAILED = "withdrawal.failed"
    WITHDRAWAL_CANCELLED = "withdrawal.cancelled"
    
    # Trade events
    TRADE_SIGNAL_GENERATED = "trade.signal_generated"
    TRADE_SUBMITTED = "trade.submitted"
    TRADE_RISK_CHECKED = "trade.risk_checked"
    TRADE_RISK_REJECTED = "trade.risk_rejected"
    TRADE_EXECUTION_STARTED = "trade.execution_started"
    TRADE_EXECUTED = "trade.executed"
    TRADE_FAILED = "trade.failed"
    TRADE_CANCELLED = "trade.cancelled"
    
    # Account events
    ACCOUNT_CREATED = "account.created"
    ACCOUNT_SUBSCRIPTION_UPGRADED = "account.subscription_upgraded"
    ACCOUNT_SUBSCRIPTION_DOWNGRADED = "account.subscription_downgraded"
    
    # Risk events
    RISK_LIMIT_EXCEEDED = "risk.limit_exceeded"
    RISK_DAILY_TRADES_EXCEEDED = "risk.daily_trades_exceeded"
    
    # Notification events
    NOTIFICATION_SENT = "notification.sent"
    NOTIFICATION_FAILED = "notification.failed"


class EventPriority(str, Enum):
    """Event processing priority."""
    CRITICAL = "critical"      # Risk violations, account issues
    HIGH = "high"              # Trade executions, withdrawals
    NORMAL = "normal"          # Deposits, notifications
    LOW = "low"                # Analytics, audit logs


class BaseEvent(BaseModel):
    """Base event class for all domain events."""
    
    event_id: str              # UUID
    event_type: EventType
    priority: EventPriority = EventPriority.NORMAL
    timestamp: datetime        # When event occurred
    correlation_id: str        # Trace correlation ID
    source_service: str        # Service that published event
    
    # Domain data
    user_id: Optional[str] = None
    entity_id: Optional[str] = None        # ID of affected entity (wallet, trade, etc.)
    entity_type: Optional[str] = None      # Type of entity
    
    # Event-specific data
    data: Dict[str, Any]       # Event-specific payload
    
    def to_json_str(self) -> str:
        """Serialize event to JSON string for Kafka."""
        return self.model_dump_json()
    
    @classmethod
    def from_json_str(cls, json_str: str) -> "BaseEvent":
        """Deserialize event from JSON string."""
        return cls.model_validate_json(json_str)


# Specific Event Classes

class DepositInitiatedEvent(BaseEvent):
    """Triggered when user initiates a deposit."""
    
    def __init__(self, 
                 user_id: str,
                 wallet_id: str,
                 asset: str,
                 amount: Decimal,
                 external_reference: str,
                 correlation_id: str,
                 source_service: str = "wallet_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.DEPOSIT_INITIATED,
            priority=EventPriority.HIGH,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            entity_id=wallet_id,
            entity_type="wallet",
            data={
                "wallet_id": wallet_id,
                "asset": asset,
                "amount": str(amount),
                "external_reference": external_reference
            }
        )


class DepositConfirmedEvent(BaseEvent):
    """Triggered when deposit is confirmed and posted to ledger."""
    
    def __init__(self,
                 user_id: str,
                 wallet_id: str,
                 asset: str,
                 amount: Decimal,
                 transaction_id: str,
                 correlation_id: str,
                 source_service: str = "wallet_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.DEPOSIT_CONFIRMED,
            priority=EventPriority.HIGH,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            entity_id=wallet_id,
            entity_type="wallet",
            data={
                "wallet_id": wallet_id,
                "asset": asset,
                "amount": str(amount),
                "transaction_id": transaction_id
            }
        )


class TradeSignalGeneratedEvent(BaseEvent):
    """Triggered when AI generates trade signal."""
    
    def __init__(self,
                 user_id: str,
                 signal_id: str,
                 asset: str,
                 signal_type: str,  # BUY, SELL, HOLD
                 confidence: float,
                 correlation_id: str,
                 source_service: str = "strategy_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.TRADE_SIGNAL_GENERATED,
            priority=EventPriority.HIGH,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            entity_id=signal_id,
            entity_type="signal",
            data={
                "asset": asset,
                "signal_type": signal_type,
                "confidence": confidence
            }
        )


class TradeSubmittedEvent(BaseEvent):
    """Triggered when trade is submitted to risk engine."""
    
    def __init__(self,
                 user_id: str,
                 trade_id: str,
                 asset: str,
                 order_type: str,
                 quantity: Decimal,
                 price: Decimal,
                 correlation_id: str,
                 source_service: str = "execution_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.TRADE_SUBMITTED,
            priority=EventPriority.HIGH,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            entity_id=trade_id,
            entity_type="trade",
            data={
                "asset": asset,
                "order_type": order_type,
                "quantity": str(quantity),
                "price": str(price)
            }
        )


class TradeExecutedEvent(BaseEvent):
    """Triggered when trade is executed on exchange."""
    
    def __init__(self,
                 user_id: str,
                 trade_id: str,
                 asset: str,
                 quantity: Decimal,
                 price: Decimal,
                 exchange: str,
                 pnl: Decimal,
                 correlation_id: str,
                 source_service: str = "execution_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.TRADE_EXECUTED,
            priority=EventPriority.HIGH,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            entity_id=trade_id,
            entity_type="trade",
            data={
                "asset": asset,
                "quantity": str(quantity),
                "price": str(price),
                "exchange": exchange,
                "pnl": str(pnl)
            }
        )


class RiskLimitExceededEvent(BaseEvent):
    """Triggered when risk limit is exceeded."""
    
    def __init__(self,
                 user_id: str,
                 limit_type: str,  # daily_trades, portfolio_loss, position_size, etc.
                 current_value: str,
                 limit_value: str,
                 correlation_id: str,
                 source_service: str = "risk_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.RISK_LIMIT_EXCEEDED,
            priority=EventPriority.CRITICAL,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            data={
                "limit_type": limit_type,
                "current_value": current_value,
                "limit_value": limit_value
            }
        )


class WithdrawalRequestedEvent(BaseEvent):
    """Triggered when user requests withdrawal."""
    
    def __init__(self,
                 user_id: str,
                 withdrawal_id: str,
                 asset: str,
                 amount: Decimal,
                 destination: str,
                 correlation_id: str,
                 source_service: str = "wallet_service"):
        super().__init__(
            event_id=str(UUID()),
            event_type=EventType.WITHDRAWAL_REQUESTED,
            priority=EventPriority.HIGH,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id,
            source_service=source_service,
            user_id=user_id,
            entity_id=withdrawal_id,
            entity_type="withdrawal",
            data={
                "asset": asset,
                "amount": str(amount),
                "destination": destination
            }
        )


# Event Handler Registry

class EventHandler:
    """Event processor that subscribes to events."""
    
    def __init__(self, event_type: EventType, handler_func: Callable):
        self.event_type = event_type
        self.handler_func = handler_func
    
    async def handle(self, event: BaseEvent) -> None:
        """Process event."""
        try:
            await self.handler_func(event)
        except Exception as e:
            logger.error(f"Error handling event {event.event_id}: {str(e)}", exc_info=True)


class EventBus:
    """In-memory event bus for testing/local development."""
    
    def __init__(self):
        self.handlers: Dict[EventType, List[EventHandler]] = {}
    
    def subscribe(self, event_type: EventType, handler_func: Callable) -> EventHandler:
        """Subscribe to event type."""
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        
        handler = EventHandler(event_type, handler_func)
        self.handlers[event_type].append(handler)
        return handler
    
    async def publish(self, event: BaseEvent) -> None:
        """Publish event to all subscribers."""
        if event.event_type not in self.handlers:
            logger.warning(f"No handlers for event type {event.event_type}")
            return
        
        for handler in self.handlers[event.event_type]:
            await handler.handle(event)


# Global event bus instance
event_bus = EventBus()

