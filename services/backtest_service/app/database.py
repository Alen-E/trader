"""Backtest Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./backtest_service.db"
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


class BacktestJob(Base):
    """Backtest job configuration and results."""
    __tablename__ = "backtest_jobs"
    
    id = Column(String(50), primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    strategy_id = Column(String(50), nullable=False, index=True)
    
    # Time period
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    
    # Configuration
    initial_capital = Column(Float, nullable=False)
    trading_pairs = Column(JSON, nullable=False)  # List of symbols
    interval = Column(String(10), default="1h")  # Candle interval
    
    # Meta
    job_status = Column(String(20), default="PENDING")  # PENDING, RUNNING, COMPLETED, FAILED
    progress_pct = Column(Float, default=0.0)
    
    # Results (if completed)
    total_return = Column(Float, nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)
    win_rate = Column(Float, nullable=True)
    profit_factor = Column(Float, nullable=True)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_sec = Column(Integer, nullable=True)
    
    # Relationships
    trades = relationship("BacktestTrade", back_populates="job", cascade="all, delete-orphan")
    equity_curve = relationship("BacktestEquityCurve", back_populates="job", cascade="all, delete-orphan")
    daily_returns = relationship("BacktestDailyReturn", back_populates="job", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_user_strategy', 'user_id', 'strategy_id'),
        Index('idx_status', 'job_status'),
    )


class BacktestTrade(Base):
    """Individual trades from backtest."""
    __tablename__ = "backtest_trades"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(50), ForeignKey("backtest_jobs.id"), nullable=False, index=True)
    
    # Trade details
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # BUY or SELL
    entry_time = Column(DateTime, nullable=False)
    entry_price = Column(Float, nullable=False)
    quantity = Column(Float, nullable=False)
    
    # Exit
    exit_time = Column(DateTime, nullable=False)
    exit_price = Column(Float, nullable=False)
    
    # P&L
    pnl = Column(Float, nullable=False)
    pnl_pct = Column(Float, nullable=False)
    
    # Metrics
    days_held = Column(Integer, nullable=True)
    return_pct = Column(Float, nullable=False)
    
    job = relationship("BacktestJob", back_populates="trades")
    
    __table_args__ = (
        Index('idx_job_time', 'job_id', 'entry_time'),
    )


class BacktestEquityCurve(Base):
    """Equity curve over time."""
    __tablename__ = "backtest_equity_curve"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(50), ForeignKey("backtest_jobs.id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    
    # Equity values
    portfolio_value = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    invested = Column(Float, nullable=False)
    drawdown_pct = Column(Float, nullable=False)
    
    job = relationship("BacktestJob", back_populates="equity_curve")
    
    __table_args__ = (
        Index('idx_job_timestamp', 'job_id', 'timestamp'),
    )


class BacktestDailyReturn(Base):
    """Daily returns during backtest."""
    __tablename__ = "backtest_daily_returns"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(50), ForeignKey("backtest_jobs.id"), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    
    # Returns
    daily_return_pct = Column(Float, nullable=False)
    cumulative_return_pct = Column(Float, nullable=False)
    
    job = relationship("BacktestJob", back_populates="daily_returns")
    
    __table_args__ = (
        Index('idx_job_date', 'job_id', 'date'),
    )


class BacktestMetrics(Base):
    """Detailed backtest metrics."""
    __tablename__ = "backtest_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(50), ForeignKey("backtest_jobs.id"), nullable=False, unique=True, index=True)
    
    # Return metrics
    total_return = Column(Float, nullable=False)
    annual_return = Column(Float, nullable=False)
    monthly_return = Column(Float, nullable=False)
    
    # Risk metrics
    sharpe_ratio = Column(Float, nullable=False)
    sortino_ratio = Column(Float, nullable=False)
    calmar_ratio = Column(Float, nullable=False)
    
    # Drawdown
    max_drawdown = Column(Float, nullable=False)
    max_drawdown_duration_days = Column(Integer, nullable=True)
    
    # Trade statistics
    total_trades = Column(Integer, nullable=False)
    winning_trades = Column(Integer, nullable=False)
    losing_trades = Column(Integer, nullable=False)
    win_rate = Column(Float, nullable=False)
    
    # P&L statistics
    avg_win = Column(Float, nullable=False)
    avg_loss = Column(Float, nullable=False)
    profit_factor = Column(Float, nullable=False)
    expectancy = Column(Float, nullable=False)
    
    # Risk
    var_95 = Column(Float, nullable=True)
    cvar_95 = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class OptimizationResult(Base):
    """Results of parameter optimization."""
    __tablename__ = "optimization_results"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    strategy_id = Column(String(50), nullable=False, index=True)
    
    # Parameters tested
    parameters = Column(JSON, nullable=False)  # {param: value, ...}
    parameter_hash = Column(String(100), unique=True)  # Hash of parameters for uniqueness
    
    # Results
    sharpe_ratio = Column(Float, nullable=False)
    total_return = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    win_rate = Column(Float, nullable=False)
    profit_factor = Column(Float, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_strategy', 'user_id', 'strategy_id'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Backtest database initialized")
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
