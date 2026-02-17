"""Fee Configuration Models."""

from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Float, Integer, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class SettlementMode(str, Enum):
    """Settlement mode for fees."""
    AUTO = "AUTO"
    ON_WITHDRAWAL = "ON_WITHDRAWAL"


class FeeConfiguration(Base):
    """Fee configuration model."""
    __tablename__ = "fee_configurations"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    platform_id = Column(String, nullable=False, unique=True, index=True)
    performance_fee_pct = Column(Float, default=20.0)
    calculation_period = Column(String, default="MONTHLY")
    settlement_mode = Column(
        SQLEnum(SettlementMode),
        default=SettlementMode.AUTO
    )
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return (
            f"<FeeConfiguration "
            f"performance_fee={self.performance_fee_pct}% "
            f"mode={self.settlement_mode}>"
        )


class HighWaterMark(Base):
    """High water mark per user."""
    __tablename__ = "high_water_marks"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String, nullable=False, unique=True, index=True)
    hwm_value = Column(Float, default=0.0)
    last_reset = Column(DateTime, default=datetime.utcnow)
    total_fees_accrued = Column(Float, default=0.0)
    total_fees_collected = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return (
            f"<HighWaterMark user={self.user_id} hwm={self.hwm_value} "
            f"fees_collected={self.total_fees_collected}>"
        )
