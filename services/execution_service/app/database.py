"""Execution Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, ForeignKey, Index, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
import os
import enum

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./execution_service.db"
)

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class OrderStatus(str, enum.Enum):
    """Order status enumeration."""
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class OrderSide(str, enum.Enum):
    """Order side enumeration."""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, enum.Enum):
    """Order type enumeration."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


class Order(Base):
    """Order record."""
    __tablename__ = "orders"
    
    id = Column(String(50), primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    strategy_id = Column(String(50), nullable=True, index=True)
    
    # Order details
    symbol = Column(String(20), nullable=False)
    side = Column(Enum(OrderSide), nullable=False)
    order_type = Column(Enum(OrderType), nullable=False)
    
    # Pricing
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=True)  # Limit price if applicable
    stop_price = Column(Float, nullable=True)  # Stop price if applicable
    
    # Execution
    filled_quantity = Column(Float, default=0.0)
    average_filled_price = Column(Float, nullable=True)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, index=True)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    filled_at = Column(DateTime, nullable=True)
    
    # Exchange details
    exchange_order_id = Column(String(100), nullable=True)
    exchange = Column(String(50), default="binance")
    
    # Metadata
    order_metadata = Column(JSON, nullable=True)
    execution_details = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_user_symbol_status', 'user_id', 'symbol', 'status'),
        Index('idx_created_status', 'created_at', 'status'),
    )


class Fill(Base):
    """Individual fill/execution of an order."""
    __tablename__ = "fills"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), ForeignKey("orders.id"), nullable=False, index=True)
    
    # Fill details
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    commission = Column(Float, default=0.0)
    
    # Timing
    filled_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Exchange fill ID
    exchange_fill_id = Column(String(100), nullable=True)


class ExecutionLog(Base):
    """Log of all executions for audit trail."""
    __tablename__ = "execution_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), nullable=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    
    # Log details
    action = Column(String(100), nullable=False)  # create, submit, fill, cancel, reject
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # State
    order_status = Column(String(50), nullable=False)
    details = Column(JSON, nullable=False)  # Full details of action
    
    __table_args__ = (
        Index('idx_order_time', 'order_id', 'timestamp'),
        Index('idx_user_time', 'user_id', 'timestamp'),
    )


class PositionSnapshot(Base):
    """Periodic snapshot of user positions."""
    __tablename__ = "position_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Position details
    symbol = Column(String(20), nullable=False)
    quantity = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    
    # P&L
    unrealized_pnl = Column(Float, nullable=True)
    unrealized_pnl_pct = Column(Float, nullable=True)
    
    __table_args__ = (
        Index('idx_user_symbol_time', 'user_id', 'symbol', 'timestamp'),
    )


class ExecutionMetrics(Base):
    """Execution quality metrics."""
    __tablename__ = "execution_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Timing metrics
    avg_latency_ms = Column(Float, nullable=True)
    max_latency_ms = Column(Float, nullable=True)
    
    # Slippage metrics
    avg_slippage_bps = Column(Float, nullable=True)  # basis points
    total_trades = Column(Integer, default=0)
    
    # Fill quality
    fill_rate = Column(Float, nullable=True)  # Percentage of orders filled
    partial_fill_count = Column(Integer, default=0)
    
    __table_args__ = (
        Index('idx_user_timestamp', 'user_id', 'timestamp'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Execution database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def get_db() -> Session:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def close_db():
    """Close database."""
    engine.dispose()
