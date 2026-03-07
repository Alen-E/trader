"""Feature Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./feature_service.db"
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


class Feature(Base):
    """Machine learning feature definitions."""
    __tablename__ = "features"
    
    id = Column(String(100), primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(String(1000), nullable=True)
    category = Column(String(100), nullable=False)  # technical, sentiment, fundamental, derived, etc.
    
    # Feature details
    feature_type = Column(String(50), nullable=False)  # numerical, categorical, time_series
    data_source = Column(String(100), nullable=False)  # where data comes from
    
    # Calculation
    calculation_config = Column(JSON, nullable=False)  # How to compute this feature
    parameters = Column(JSON, nullable=True)  # Feature parameters
    
    # Metadata
    version = Column(String(50), default="1.0.0")
    is_active = Column(Integer, default=1, index=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    feature_values = relationship("FeatureValue", back_populates="feature", cascade="all, delete-orphan")
    correlations = relationship("FeatureCorrelation", back_populates="feature", cascade="all, delete-orphan")


class FeatureValue(Base):
    """Pre-computed feature values."""
    __tablename__ = "feature_values"
    
    id = Column(Integer, primary_key=True, index=True)
    feature_id = Column(String(100), ForeignKey("features.id"), nullable=False, index=True)
    
    # Temporal key
    symbol = Column(String(20), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    
    # Value
    value = Column(Float, nullable=False)
    
    # Quality
    is_valid = Column(Integer, default=1)  # Data quality flag
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    feature = relationship("Feature", back_populates="feature_values")
    
    __table_args__ = (
        Index('idx_feature_symbol_time', 'feature_id', 'symbol', 'timestamp'),
    )


class FeatureCorrelation(Base):
    """Feature correlation matrix."""
    __tablename__ = "feature_correlations"
    
    id = Column(Integer, primary_key=True, index=True)
    feature_id = Column(String(100), ForeignKey("features.id"), nullable=False)
    correlated_feature_id = Column(String(100), nullable=False)
    
    # Correlation metrics
    correlation_coefficient = Column(Float, nullable=False)
    p_value = Column(Float, nullable=True)  # Statistical significance
    
    # Time window
    calculation_period = Column(String(50), default="30d")  # 7d, 30d, 90d, 1y
    calculated_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    feature = relationship("Feature", back_populates="correlations")
    
    __table_args__ = (
        Index('idx_feature_correlation', 'feature_id', 'correlated_feature_id'),
    )


class FeatureImportance(Base):
    """Feature importance scores from ML models."""
    __tablename__ = "feature_importance"
    
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(String(100), nullable=False, index=True)
    feature_id = Column(String(100), ForeignKey("features.id"), nullable=False, index=True)
    
    # Importance scores
    importance_score = Column(Float, nullable=False)  # 0-1
    rank = Column(Integer, nullable=False)
    shap_value = Column(Float, nullable=True)  # SHAP importance
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_model_feature', 'model_id', 'feature_id'),
    )


class FeatureStore(Base):
    """Historical feature values for training."""
    __tablename__ = "feature_store"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    
    # Features (binary representation)
    features = Column(JSON, nullable=False)  # {feature_id: value, ...}
    target = Column(Float, nullable=True)  # Target variable for supervised learning
    
    # Metadata
    is_valid = Column(Integer, default=1)  # Quality flag
    
    __table_args__ = (
        Index('idx_symbol_time', 'symbol', 'timestamp'),
    )


class FeatureValidation(Base):
    """Feature validation metrics."""
    __tablename__ = "feature_validation"
    
    id = Column(Integer, primary_key=True, index=True)
    feature_id = Column(String(100), ForeignKey("features.id"), nullable=False)
    
    # Validation metrics
    null_percentage = Column(Float, nullable=True)  # % null values
    outlier_percentage = Column(Float, nullable=True)  # % outliers
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    mean_value = Column(Float, nullable=True)
    std_dev = Column(Float, nullable=True)
    
    # Validation status
    validation_passed = Column(Integer, default=1)
    last_validated = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_feature_validation', 'feature_id', 'last_validated'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Feature database initialized")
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
