"""Audit Log Models."""

from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Float, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import JSON

Base = declarative_base()


class AuditEventType(str, Enum):
    """Audit event types."""
    TRADE_EXECUTED = "TRADE_EXECUTED"
    WALLET_DEPOSIT = "WALLET_DEPOSIT"
    WALLET_WITHDRAWAL = "WALLET_WITHDRAWAL"
    FEE_DEDUCTED = "FEE_DEDUCTED"
    USER_CONSENT = "USER_CONSENT"
    ACCOUNT_CREATED = "ACCOUNT_CREATED"
    ACCOUNT_CLOSED = "ACCOUNT_CLOSED"
    COMPLIANCE_CHECK = "COMPLIANCE_CHECK"


class AuditLog(Base):
    """Immutable audit log."""
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False, index=True)
    event_timestamp = Column(DateTime, nullable=False, index=True)
    sequence_number = Column(String, nullable=False, index=True)
    description = Column(Text)
    amount = Column(Float, nullable=True)
    metadata_json = Column(Text, nullable=True)  # JSON serialized
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_user_timestamp', 'user_id', 'created_at'),
        Index('idx_event_type_timestamp', 'event_type', 'created_at'),
        Index('idx_user_event', 'user_id', 'event_type'),
    )

    def __repr__(self):
        return (
            f"<AuditLog user={self.user_id} "
            f"event={self.event_type} timestamp={self.event_timestamp}>"
        )
