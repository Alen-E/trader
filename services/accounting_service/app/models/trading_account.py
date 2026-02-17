"""Trading Account Model."""

from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Float, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID

Base = declarative_base()


class AllocationStatus(str, Enum):
    """Allocation status."""
    PENDING = "PENDING"
    ALLOCATED = "ALLOCATED"
    RELEASED = "RELEASED"
    REVOKED = "REVOKED"


class TradingAccount(Base):
    """Trading account model."""
    __tablename__ = "trading_accounts"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String, nullable=False, index=True)
    wallet_balance = Column(Float, default=0.0)
    trading_balance = Column(Float, default=0.0)
    allocated_amount = Column(Float, default=0.0)
    max_trading_loss = Column(Float, nullable=True)
    status = Column(SQLEnum(AllocationStatus), default=AllocationStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<TradingAccount user_id={self.user_id} trading_balance={self.trading_balance}>"
