"""Data Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, Index, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os

logger = logging.getLogger(__name__)

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./data_service.db"
)

# Create engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class PriceData(Base):
    """Market price data (OHLCV)."""
    __tablename__ = "price_data"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    
    # Metadata
    source = Column(String(50), default="binance")
    interval = Column(String(10), default="1h")  # 1m, 5m, 1h, 4h, 1d, etc.
    
    # Create composite index for efficient queries
    __table_args__ = (
        Index('idx_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_symbol_interval', 'symbol', 'interval'),
    )


class IndicatorData(Base):
    """Pre-calculated technical indicators."""
    __tablename__ = "indicator_data"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    interval = Column(String(10), default="1h")
    
    # Popular indicators
    sma_20 = Column(Float, nullable=True)
    sma_50 = Column(Float, nullable=True)
    sma_200 = Column(Float, nullable=True)
    ema_12 = Column(Float, nullable=True)
    ema_26 = Column(Float, nullable=True)
    macd = Column(Float, nullable=True)
    rsi_14 = Column(Float, nullable=True)
    bollinger_upper = Column(Float, nullable=True)
    bollinger_middle = Column(Float, nullable=True)
    bollinger_lower = Column(Float, nullable=True)
    atr_14 = Column(Float, nullable=True)
    
    # Additional indicators JSON
    custom_indicators = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_indicator_symbol_timestamp', 'symbol', 'timestamp'),
    )


class MarketEvent(Base):
    """Market events (earnings, dividends, splits, etc.)."""
    __tablename__ = "market_events"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    event_date = Column(DateTime, nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # earnings, dividend, split, news, etc.
    description = Column(String(500), nullable=True)
    impact_level = Column(String(20), default="medium")  # low, medium, high, critical
    
    created_at = Column(DateTime, default=datetime.utcnow)


class DataCache(Base):
    """Cache for frequently accessed data."""
    __tablename__ = "data_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(255), unique=True, nullable=False, index=True)
    value = Column(JSON, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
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
    """Close database connections."""
    engine.dispose()
