"""Broker Service Database Models

Tracks broker orders, executions, account state, and audit logs.
Supports multiple brokers (Binance, Bybit, etc).
"""

import os
from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, Index, Numeric, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./broker_service.db")

# Production PostgreSQL settings
if "postgresql" in DATABASE_URL:
    engine = create_engine(
        DATABASE_URL,
        poolclass=QueuePool,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        echo=False
    )
else:
    # Development SQLite
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class BrokerType(str, Enum):
    """Supported broker types"""
    BINANCE = "binance"
    BYBIT = "bybit"
    BITGET = "bitget"


class OrderType(str, Enum):
    """Order types"""
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"


class OrderStatus(str, Enum):
    """Order statuses"""
    PENDING = "pending"
    SUBMITTED = "submitted"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    FAILED = "failed"
    EXPIRED = "expired"


class BrokerAccount(Base):
    """Broker account configuration"""
    __tablename__ = "broker_accounts"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(50), nullable=False, unique=True)
    broker_type = Column(String(20), nullable=False)  # binance, bybit, etc
    api_key_hash = Column(String(255), nullable=False)  # Never store raw key
    is_testnet = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_id', 'user_id'),
        Index('idx_broker_type', 'broker_type'),
    )


class BrokerOrder(Base):
    """Broker order record"""
    __tablename__ = "broker_orders"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(50), nullable=False)
    broker_type = Column(String(20), nullable=False)
    account_id = Column(Integer)
    
    # Order IDs
    internal_order_id = Column(String(100), unique=True, nullable=False)
    broker_order_id = Column(String(100), nullable=True)  # Exchange order ID
    client_order_id = Column(String(100), nullable=True)  # For idempotency
    
    # Order details
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # BUY or SELL
    order_type = Column(String(20), nullable=False)  # market, limit, stop_loss, take_profit
    
    # Quantities and prices
    quantity = Column(Numeric(20, 8), nullable=False)
    price = Column(Numeric(20, 8), nullable=True)  # None for market orders
    stop_price = Column(Numeric(20, 8), nullable=True)  # For stop-loss/take-profit
    filled_quantity = Column(Numeric(20, 8), default=0)
    
    # Status and fees
    status = Column(String(20), nullable=False, default="pending")
    commission_amount = Column(Numeric(20, 8), default=0)
    commission_asset = Column(String(10), default="USDT")
    
    # Timestamps
    submitted_at = Column(DateTime, default=datetime.utcnow)
    filled_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Error tracking
    error_message = Column(String(500), nullable=True)
    error_code = Column(String(50), nullable=True)
    
    __table_args__ = (
        Index('idx_user_id_symbol', 'user_id', 'symbol'),
        Index('idx_status', 'status'),
        Index('idx_submitted_at', 'submitted_at'),
        Index('idx_broker_order_id', 'broker_order_id'),
    )


class BrokerFill(Base):
    """Broker trade fill"""
    __tablename__ = "broker_fills"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(50), nullable=False)
    broker_order_id = Column(String(100), nullable=False)
    
    # Trade details
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    price = Column(Numeric(20, 8), nullable=False)
    
    # Commission
    commission = Column(Numeric(20, 8), nullable=False)
    commission_asset = Column(String(10), default="USDT")
    
    # Realized P&L (if closing a position)
    realized_pnl = Column(Numeric(20, 8), nullable=True)
    realized_pnl_pct = Column(Numeric(10, 4), nullable=True)
    
    # Timestamps
    filled_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_id', 'user_id'),
        Index('idx_symbol', 'symbol'),
        Index('idx_filled_at', 'filled_at'),
    )


class BrokerBalance(Base):
    """Account balance snapshot"""
    __tablename__ = "broker_balances"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(50), nullable=False)
    broker_type = Column(String(20), nullable=False)
    
    # Asset balances
    asset = Column(String(10), nullable=False)
    free_balance = Column(Numeric(20, 8), nullable=False)
    locked_balance = Column(Numeric(20, 8), nullable=False)
    total_balance = Column(Numeric(20, 8), nullable=False)
    
    # Snapshot metadata
    is_latest = Column(Boolean, default=True)
    synced_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_id_asset', 'user_id', 'asset'),
        Index('idx_latest', 'is_latest', 'user_id'),
    )


class ExchangeInfo(Base):
    """Cached exchange info (symbols, precision, etc)"""
    __tablename__ = "exchange_info"
    
    id = Column(Integer, primary_key=True)
    broker_type = Column(String(20), nullable=False, unique=True)
    
    # Exchange info cache as JSON
    symbols = Column(JSON, nullable=False)  # List of symbols with precision
    filters = Column(JSON, nullable=False)  # Min notional, step size, etc
    
    # Metadata
    synced_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_broker_type', 'broker_type'),
    )


class BrokerAuditLog(Base):
    """Audit log for broker operations"""
    __tablename__ = "broker_audit_logs"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(50), nullable=False)
    broker_type = Column(String(20), nullable=False)
    
    # Operation details
    operation = Column(String(50), nullable=False)  # place_order, cancel_order, etc
    symbol = Column(String(20), nullable=True)
    
    # Order reference
    order_id = Column(String(100), nullable=True)
    broker_order_id = Column(String(100), nullable=True)
    
    # Status
    success = Column(Boolean, nullable=False)
    message = Column(String(500), nullable=True)
    
    # IP and user agent (for security audit)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_id', 'user_id'),
        Index('idx_operation', 'operation'),
        Index('idx_created_at', 'created_at'),
    )


class HealthCheck(Base):
    """Broker connection health check"""
    __tablename__ = "health_checks"
    
    id = Column(Integer, primary_key=True)
    broker_type = Column(String(20), nullable=False)
    
    # Health status
    is_healthy = Column(Boolean, nullable=False)
    last_ping_latency_ms = Column(Integer, nullable=True)
    
    # Error info if unhealthy
    error_message = Column(String(255), nullable=True)
    
    # Metadata
    checked_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_broker_type', 'broker_type'),
        Index('idx_checked_at', 'checked_at'),
    )


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    logger = os.getenv("LOG", False)
    if logger:
        print("[DB] Broker service database initialized")
