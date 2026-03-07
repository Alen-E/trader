"""Dashboard Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./dashboard_service.db"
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


class DashboardPreference(Base):
    """User dashboard preferences and layout."""
    __tablename__ = "dashboard_preferences"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, unique=True, index=True)
    
    # Theme and display
    theme = Column(String(20), default="light")  # light, dark
    currency = Column(String(10), default="USD")
    
    # Widget layout
    widget_layout = Column(JSON, nullable=False)  # Widget positions and sizes
    enabled_widgets = Column(JSON, nullable=False)  # List of enabled widgets
    
    # Refresh settings
    auto_refresh_seconds = Column(Integer, default=5)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PortfolioSnapshot(Base):
    """Periodic portfolio snapshots for dashboard."""
    __tablename__ = "portfolio_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Portfolio values
    total_value = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    invested = Column(Float, nullable=False)
    leverage = Column(Float, default=1.0)
    
    # Returns
    daily_return = Column(Float, nullable=False)
    daily_return_pct = Column(Float, nullable=False)
    weekly_return = Column(Float, nullable=True)
    monthly_return = Column(Float, nullable=True)
    ytd_return = Column(Float, nullable=True)
    
    # Risk
    current_drawdown = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    volatility_daily = Column(Float, nullable=True)
    
    # Holdings summary
    num_positions = Column(Integer, default=0)
    top_holdings = Column(JSON, nullable=True)  # Top 5 positions
    sector_allocation = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_user_timestamp', 'user_id', 'timestamp'),
    )


class PositionSummary(Base):
    """Summary of current positions for dashboard."""
    __tablename__ = "position_summary"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    symbol = Column(String(20), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Position details
    quantity = Column(Float, nullable=False)
    average_cost = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    
    # Value
    market_value = Column(Float, nullable=False)
    cost_basis = Column(Float, nullable=False)
    
    # P&L
    unrealized_pnl = Column(Float, nullable=False)
    unrealized_pnl_pct = Column(Float, nullable=False)
    
    # Weight in portfolio
    weight_pct = Column(Float, nullable=False)
    
    __table_args__ = (
        Index('idx_user_symbol_time', 'user_id', 'symbol', 'timestamp'),
    )


class TradeSummary(Base):
    """Summary of trades for dashboard."""
    __tablename__ = "trade_summary"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Daily trade summary
    date = Column(DateTime, nullable=False)
    num_trades = Column(Integer, default=0)
    
    # Performance
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, nullable=True)
    
    # Returns
    daily_realized_pnl = Column(Float, nullable=True)
    daily_pnl_pct = Column(Float, nullable=True)
    
    # Most active symbols
    symbols_traded = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_user_date', 'user_id', 'date'),
    )


class AlertNotification(Base):
    """Alerts and notifications for dashboard."""
    __tablename__ = "alert_notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    
    # Alert details
    title = Column(String(200), nullable=False)
    message = Column(String(1000), nullable=False)
    alert_type = Column(String(50), nullable=False)  # price_target, profit_target, stop_loss, etc.
    severity = Column(String(20), default="info")  # info, warning, critical
    
    # Status
    is_read = Column(Integer, default=0, index=True)
    
    # Trigger
    triggered_at = Column(DateTime, nullable=True)
    
    # Metadata
    related_symbol = Column(String(20), nullable=True)
    related_trade_id = Column(String(50), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    read_at = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index('idx_user_read', 'user_id', 'is_read'),
    )


class ReportGeneration(Base):
    """Track generated reports for dashboard."""
    __tablename__ = "report_generation"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    
    # Report details
    report_type = Column(String(50), nullable=False)  # daily, weekly, monthly, quarterly
    report_period_start = Column(DateTime, nullable=False)
    report_period_end = Column(DateTime, nullable=False)
    
    # Generation
    generated_at = Column(DateTime, nullable=False)
    generated_by = Column(String(50), nullable=True)  # user or system
    
    # Content
    report_data = Column(JSON, nullable=False)  # Actually long summary data
    metrics = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_type', 'user_id', 'report_type'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Dashboard database initialized")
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
