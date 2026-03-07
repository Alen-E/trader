"""Risk Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, ForeignKey, Index, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./risk_service.db"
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


class RiskLimit(Base):
    """Risk limits configuration for users."""
    __tablename__ = "risk_limits"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, unique=True, index=True)
    
    # Portfolio limits
    max_portfolio_value = Column(Float, nullable=True)  # Max portfolio size
    max_leverage = Column(Float, default=1.0)  # Max leverage ratio
    max_position_size_pct = Column(Float, default=0.1)  # Max position as % of portfolio
    
    # Drawdown limits
    max_drawdown_pct = Column(Float, default=0.2)  # 20% max drawdown
    max_daily_loss_pct = Column(Float, default=0.05)  # 5% daily loss limit
    max_monthly_loss_pct = Column(Float, default=0.1)  # 10% monthly loss limit
    
    # Concentration limits
    max_sector_exposure_pct = Column(Float, default=0.3)  # Max sector exposure
    max_single_position_pct = Column(Float, default=0.15)  # Max single position
    
    # Created/Updated
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RiskViolation(Base):
    """Risk limit violations."""
    __tablename__ = "risk_violations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    
    # Violation details
    violation_type = Column(String(100), nullable=False)  # drawdown, leverage, position_size, etc.
    limit_value = Column(Float, nullable=False)  # The limit that was violated
    current_value = Column(Float, nullable=False)  # Current value that violated it
    severity = Column(String(20), default="medium")  # low, medium, high, critical
    
    # Action taken
    action_taken = Column(String(200), nullable=True)  # reduce_positions, halt_trading, etc.
    is_resolved = Column(Boolean, default=False, index=True)
    
    # Timing
    detected_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Details
    details = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_user_unresolved', 'user_id', 'is_resolved'),
    )


class PortfolioRiskMetrics(Base):
    """Real-time portfolio risk metrics."""
    __tablename__ = "portfolio_risk_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Value at Risk
    var_95 = Column(Float, nullable=True)  # Value at Risk at 95% confidence
    cvar_95 = Column(Float, nullable=True)  # Conditional Value at Risk
    var_99 = Column(Float, nullable=True)  # Value at Risk at 99% confidence
    
    # Portfolio metrics
    total_value = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    invested = Column(Float, nullable=False)
    leverage_ratio = Column(Float, nullable=False)
    
    # Drawdown metrics
    current_drawdown_pct = Column(Float, nullable=False)
    max_drawdown_pct = Column(Float, nullable=False)
    days_to_recovery = Column(Integer, nullable=True)
    
    # Volatility
    daily_volatility = Column(Float, nullable=True)
    annual_volatility = Column(Float, nullable=True)
    
    # Diversification
    num_positions = Column(Integer, default=0)
    concentration_ratio = Column(Float, nullable=True)  # HHI index
    sector_concentration = Column(JSON, nullable=True)
    
    # Sector/asset exposure
    sector_exposure = Column(JSON, nullable=True)
    asset_class_exposure = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_user_timestamp', 'user_id', 'timestamp'),
    )


class ExposureLimit(Base):
    """Exposure limits by sector/asset class."""
    __tablename__ = "exposure_limits"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    exposure_type = Column(String(50), nullable=False)  # sector, asset_class, geography, etc.
    exposure_key = Column(String(100), nullable=False)  # e.g., "technology", "equity", "us", etc.
    
    # Limits
    max_exposure_pct = Column(Float, nullable=False)  # Max % of portfolio
    current_exposure_pct = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_type_key', 'user_id', 'exposure_type', 'exposure_key'),
    )


class CorrelationMatrix(Base):
    """Correlation matrix for risk modeling."""
    __tablename__ = "correlation_matrix"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Correlation data
    asset1 = Column(String(20), nullable=False)
    asset2 = Column(String(20), nullable=False)
    correlation = Column(Float, nullable=False)
    
    __table_args__ = (
        Index('idx_user_timestamp', 'user_id', 'timestamp'),
        Index('idx_asset_assets', 'user_id', 'asset1', 'asset2'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Risk database initialized")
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
