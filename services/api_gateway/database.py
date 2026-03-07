"""API Gateway Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, DateTime, Integer, JSON, Float, Index, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./api_gateway.db"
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


class APIRequest(Base):
    """Log of all API requests for audit and monitoring."""
    __tablename__ = "api_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(String(50), unique=True, nullable=False, index=True)
    correlation_id = Column(String(50), nullable=True, index=True)
    
    # Request details
    user_id = Column(String(50), nullable=True, index=True)
    method = Column(String(10), nullable=False)
    endpoint = Column(String(500), nullable=False)
    service = Column(String(50), nullable=False)  # Routed to service
    
    # Request data
    status_code = Column(Integer, nullable=True, index=True)
    response_time_ms = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Metadata
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(50), nullable=True)
    details = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_user_service', 'user_id', 'service'),
        Index('idx_correlation_id', 'correlation_id'),
    )


class ServiceHealth(Base):
    """Service health status for routing decisions."""
    __tablename__ = "service_health"
    
    id = Column(Integer, primary_key=True, index=True)
    service_name = Column(String(50), nullable=False, unique=True, index=True)
    
    # Health status
    is_healthy = Column(Boolean, default=True)
    response_time_ms = Column(Float, nullable=True)
    last_check = Column(DateTime, default=datetime.utcnow)
    consecutive_failures = Column(Integer, default=0)
    
    # Details
    details = Column(JSON, nullable=True)


class RateLimitQuota(Base):
    """Rate limit quotas per user/IP."""
    __tablename__ = "rate_limit_quota"
    
    id = Column(Integer, primary_key=True, index=True)
    identifier = Column(String(100), nullable=False, unique=True, index=True)  # user_id or IP
    identifier_type = Column(String(20), nullable=False)  # "user" or "ip"
    
    # Quota
    requests_per_minute = Column(Integer, default=100)
    requests_per_hour = Column(Integer, default=5000)
    requests_per_day = Column(Integer, default=50000)
    
    # Current usage (reset on interval)
    current_minute_requests = Column(Integer, default=0)
    current_hour_requests = Column(Integer, default=0)
    current_day_requests = Column(Integer, default=0)
    
    # Tracking
    last_request_time = Column(DateTime, nullable=True)
    minute_window_start = Column(DateTime, nullable=True)
    hour_window_start = Column(DateTime, nullable=True)
    day_window_start = Column(DateTime, nullable=True)
    
    # Status
    is_blocked = Column(Boolean, default=False)
    blocked_until = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RouteConfig(Base):
    """Gateway routing configuration."""
    __tablename__ = "route_config"
    
    id = Column(Integer, primary_key=True, index=True)
    path_pattern = Column(String(500), nullable=False, unique=True, index=True)
    target_service = Column(String(50), nullable=False)
    
    # Routing rules
    requires_auth = Column(Boolean, default=True)
    requires_admin = Column(Boolean, default=False)
    methods = Column(String(100), nullable=False)  # "GET,POST,PUT"
    
    # Load balancing
    load_balance_strategy = Column(String(50), default="round_robin")  # round_robin, least_conn, random
    
    # Circuit breaker
    enable_circuit_breaker = Column(Boolean, default=True)
    circuit_breaker_threshold = Column(Integer, default=5)
    circuit_breaker_timeout_sec = Column(Integer, default=60)
    
    # Rate limiting per service
    rate_limit_per_user = Column(Integer, default=1000)  # per hour
    
    # Timeout
    timeout_sec = Column(Integer, default=30)
    
    # Retry
    enable_retry = Column(Boolean, default=True)
    max_retries = Column(Integer, default=3)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("API Gateway database initialized")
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
