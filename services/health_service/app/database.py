"""Health Service Database Module."""

import logging
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, Index, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./health_service.db"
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


class ServiceHealthCheck(Base):
    """Health check results for services."""
    __tablename__ = "service_health_check"
    
    id = Column(Integer, primary_key=True, index=True)
    service_name = Column(String(100), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Health status
    is_healthy = Column(Boolean, default=True)
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Float, nullable=True)
    
    # Checks performed
    checks = Column(JSON, nullable=False)  # {check_name: status, ...}
    
    # Error details
    error_message = Column(String(500), nullable=True)
    error_details = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_service_timestamp', 'service_name', 'timestamp'),
        Index('idx_service_health', 'service_name', 'is_healthy'),
    )


class SystemMetrics(Base):
    """System-wide metrics."""
    __tablename__ = "system_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # CPU metrics
    cpu_percent = Column(Float, nullable=True)
    cpu_count = Column(Integer, nullable=True)
    
    # Memory metrics
    memory_percent = Column(Float, nullable=True)
    memory_available_mb = Column(Float, nullable=True)
    memory_used_mb = Column(Float, nullable=True)
    
    # Disk metrics
    disk_percent = Column(Float, nullable=True)
    disk_free_gb = Column(Float, nullable=True)
    disk_used_gb = Column(Float, nullable=True)
    
    # Network metrics
    network_latency_ms = Column(Float, nullable=True)
    network_packet_loss_pct = Column(Float, nullable=True)
    
    # Application metrics
    active_connections = Column(Integer, nullable=True)
    pending_requests = Column(Integer, nullable=True)
    
    # Queue depths (if any)
    queue_depth = Column(JSON, nullable=True)  # {queue_name: depth, ...}
    
    __table_args__ = (
        Index('idx_timestamp', 'timestamp'),
    )


class AlertHistory(Base):
    """Alert escalation history."""
    __tablename__ = "alert_history"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(100), nullable=False)  # service_down, high_latency, etc.
    
    # Alert details
    service_name = Column(String(100), nullable=True)
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    
    # Timing
    detected_at = Column(DateTime, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Details
    message = Column(String(500), nullable=False)
    details = Column(JSON, nullable=True)
    
    # Action taken
    action_taken = Column(String(200), nullable=True)
    auto_remediated = Column(Boolean, default=False)
    
    __table_args__ = (
        Index('idx_alert_timestamp', 'alert_type', 'detected_at'),
        Index('idx_unresolved', 'resolved_at'),
    )


class DependencyHealth(Base):
    """Health of external dependencies."""
    __tablename__ = "dependency_health"
    
    id = Column(Integer, primary_key=True, index=True)
    dependency_name = Column(String(100), nullable=False, unique=True, index=True)
    dependency_type = Column(String(50), nullable=False)  # database, api, cache, queue, etc.
    
    # Health status
    is_available = Column(Boolean, default=True)
    last_check = Column(DateTime, default=datetime.utcnow)
    consecutive_failures = Column(Integer, default=0)
    
    # Performance
    avg_response_time_ms = Column(Float, nullable=True)
    uptime_pct = Column(Float, default=100.0)
    
    # Details
    endpoint = Column(String(200), nullable=True)
    version = Column(String(50), nullable=True)
    details = Column(JSON, nullable=True)


class MetricsThrreshold(Base):
    """Thresholds for alerting."""
    __tablename__ = "metrics_threshold"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), nullable=False, unique=True)
    
    # Thresholds
    warning_threshold = Column(Float, nullable=False)
    critical_threshold = Column(Float, nullable=False)
    
    # Comparison
    comparison_operator = Column(String(20), default=">")  # >, <, ==, !=
    
    # Cooldown (to prevent spam)
    alert_cooldown_minutes = Column(Integer, default=5)
    
    # Status
    is_enabled = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class HealthCheckConfiguration(Base):
    """Configuration for health checks."""
    __tablename__ = "health_check_config"
    
    id = Column(Integer, primary_key=True, index=True)
    service_name = Column(String(100), nullable=False, unique=True, index=True)
    
    # Check configuration
    check_interval_seconds = Column(Integer, default=60)
    timeout_seconds = Column(Integer, default=10)
    retries = Column(Integer, default=3)
    
    # Health endpoint
    health_endpoint = Column(String(500), nullable=False)
    expected_status_codes = Column(JSON, default=[200])
    
    # Checks to perform
    checks = Column(JSON, default={})  # {check_name: config, ...}
    
    # Status
    is_enabled = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_enabled', 'is_enabled'),
    )


def init_db():
    """Initialize database."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Health service database initialized")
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
