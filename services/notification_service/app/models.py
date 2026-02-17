"""Notification Service Database Models."""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from enum import Enum

Base = declarative_base()


class NotificationStatus(str, Enum):
    """Notification status enum."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    RETRYING = "retrying"


class NotificationChannel(str, Enum):
    """Notification channel enum."""
    EMAIL = "email"
    WEBHOOK = "webhook"
    SMS = "sms"


class NotificationTrigger(str, Enum):
    """Notification trigger types."""
    DEPOSIT_CONFIRMED = "deposit_confirmed"
    WITHDRAWAL_EXECUTED = "withdrawal_executed"
    TRADE_COMPLETED = "trade_completed"
    FEE_DEDUCTED = "fee_deducted"
    SECURITY_ALERT = "security_alert"


class Notification(Base):
    """Notification model."""
    
    __tablename__ = "notifications"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    trigger_type = Column(SQLEnum(NotificationTrigger), nullable=False)
    channel = Column(SQLEnum(NotificationChannel), nullable=False)
    recipient = Column(String(255), nullable=False)  # email or webhook URL or phone
    subject = Column(String(255), nullable=True)
    body = Column(Text, nullable=False)
    status = Column(SQLEnum(NotificationStatus), default=NotificationStatus.PENDING)
    retry_count = Column(String(36), default="0")
    idempotency_key = Column(String(255), unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "trigger_type": self.trigger_type.value if self.trigger_type else None,
            "channel": self.channel.value if self.channel else None,
            "recipient": self.recipient,
            "subject": self.subject,
            "body": self.body,
            "status": self.status.value if self.status else None,
            "retry_count": self.retry_count,
            "idempotency_key": self.idempotency_key,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "error_message": self.error_message,
        }
