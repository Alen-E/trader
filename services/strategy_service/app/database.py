"""Strategy Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, Bool, DateTime, Integer, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./strategy_service.db"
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


class Strategy(Base):
    """Trading strategy definition."""
    __tablename__ = "strategies"
    
    id = Column(String(50), primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(1000), nullable=True)
    strategy_type = Column(String(50), nullable=False)  # momentum, mean_reversion, arbitrage, etc.
    
    # Configuration
    config = Column(JSON, nullable=False)  # Strategy parameters
    entry_rules = Column(JSON, nullable=False)  # Entry condition rules
    exit_rules = Column(JSON, nullable=False)  # Exit condition rules
    risk_rules = Column(JSON, nullable=False)  # Risk management rules
    
    # Status
    is_active = Column(Bool, default=False, index=True)
    is_backtested = Column(Bool, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deployed_at = Column(DateTime, nullable=True)
    
    # Relationships
    backtest_results = relationship("BacktestResult", back_populates="strategy", cascade="all, delete-orphan")
    live_trades = relationship("LiveTrade", back_populates="strategy", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_user_active', 'user_id', 'is_active'),
    )


class BacktestResult(Base):
    """Backtesting results for strategy."""
    __tablename__ = "backtest_results"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(String(50), ForeignKey("strategies.id"), nullable=False, index=True)
    
    # Time period
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    
    # Performance metrics
    total_return = Column(Float, nullable=False)
    annual_return = Column(Float, nullable=False)
    sharpe_ratio = Column(Float, nullable=False)
    sortino_ratio = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    win_rate = Column(Float, nullable=False)
    profit_factor = Column(Float, nullable=False)
    
    # Trade statistics
    total_trades = Column(Integer, nullable=False)
    winning_trades = Column(Integer, nullable=False)
    losing_trades = Column(Integer, nullable=False)
    avg_win = Column(Float, nullable=False)
    avg_loss = Column(Float, nullable=False)
    
    # Risk metrics
    var_95 = Column(Float, nullable=True)  # Value at Risk
    cvar_95 = Column(Float, nullable=True)  # Conditional VaR
    max_consecutive_losses = Column(Integer, nullable=True)
    
    # Additional metrics
    recovery_factor = Column(Float, nullable=True)
    calmar_ratio = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    strategy = relationship("Strategy", back_populates="backtest_results")
    
    __table_args__ = (
        Index('idx_strategy_date', 'strategy_id', 'start_date'),
    )


class LiveTrade(Base):
    """Live trades executed by strategy."""
    __tablename__ = "live_trades"
    
    id = Column(String(50), primary_key=True, index=True)
    strategy_id = Column(String(50), ForeignKey("strategies.id"), nullable=False, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    
    # Trade details
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # BUY or SELL
    entry_price = Column(Float, nullable=False)
    entry_time = Column(DateTime, nullable=False, index=True)
    entry_signal = Column(String(500), nullable=True)  # Signal that triggered trade
    
    # Position size
    quantity = Column(Float, nullable=False)
    notional_value = Column(Float, nullable=False)
    
    # Exit (if closed)
    exit_price = Column(Float, nullable=True)
    exit_time = Column(DateTime, nullable=True)
    exit_reason = Column(String(500), nullable=True)  # profit_target, stop_loss, signal, manual, etc.
    
    # P&L
    pnl = Column(Float, nullable=True)
    pnl_pct = Column(Float, nullable=True)
    
    # Status
    status = Column(String(20), default="OPEN", index=True)  # OPEN, CLOSED, CANCELLED
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    strategy = relationship("Strategy", back_populates="live_trades")
    
    __table_args__ = (
        Index('idx_strategy_symbol_status', 'strategy_id', 'symbol', 'status'),
        Index('idx_user_time', 'user_id', 'entry_time'),
    )


class StrategyPerformance(Base):
    """Real-time strategy performance metrics."""
    __tablename__ = "strategy_performance"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(String(50), ForeignKey("strategies.id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    
    # Current metrics (rolling)
    daily_return = Column(Float, nullable=True)
    weekly_return = Column(Float, nullable=True)
    monthly_return = Column(Float, nullable=True)
    
    # Performance
    current_drawdown = Column(Float, nullable=True)
    realized_pnl = Column(Float, nullable=True)
    unrealized_pnl = Column(Float, nullable=True)
    
    # Risk
    current_volatility = Column(Float, nullable=True)
    beta = Column(Float, nullable=True)
    
    __table_args__ = (
        Index('idx_strategy_timestamp', 'strategy_id', 'timestamp'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Strategy database initialized")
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
