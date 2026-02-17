"""
Phase 0 Logging System

Structured JSON logging with correlation IDs.
All timestamps in UTC ISO8601.
No print() anywhere.
"""

import json
import logging
import sys
from typing import Any, Dict, Optional
from datetime import datetime

from .config import get_config


# Import time utilities - avoiding circular imports
def get_utc_timestamp():
    """Get current UTC timestamp."""
    from ..utils.time import get_current_time_utc
    return get_current_time_utc()


class JSONFormatter(logging.Formatter):
    """Format logs as JSON for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON.

        Args:
            record: LogRecord from logger

        Returns:
            JSON string
        """
        config = get_config()

        log_data: Dict[str, Any] = {
            "timestamp": get_utc_timestamp().isoformat() + "Z",
            "service": config.SERVICE_NAME,
            "environment": config.ENVIRONMENT,
            "level": record.levelname,
            "message": record.getMessage(),
        }

        # Add correlation ID if present
        if hasattr(record, "correlation_id"):
            log_data["correlation_id"] = record.correlation_id

        # Add request ID if present
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add any extra fields
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)

        return json.dumps(log_data, default=str)


class CorrelationIDFilter(logging.Filter):
    """Add correlation ID to all log records."""

    def __init__(self, correlation_id: Optional[str] = None):
        """
        Initialize filter.

        Args:
            correlation_id: Correlation ID to inject into logs
        """
        super().__init__()
        self.correlation_id = correlation_id

    def filter(self, record: logging.LogRecord) -> bool:
        """Add correlation ID to record."""
        if self.correlation_id:
            record.correlation_id = self.correlation_id
        return True


def get_logger(name: str, correlation_id: Optional[str] = None) -> logging.Logger:
    """
    Get a structured logger.

    Args:
        name: Logger name (typically __name__)
        correlation_id: Optional correlation ID for request tracing

    Returns:
        Configured logger
    """
    config = get_config()

    logger = logging.getLogger(name)

    # Only configure if not already configured
    if not logger.handlers:
        logger.setLevel(config.LOG_LEVEL)

        # Console handler with JSON formatter
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JSONFormatter())

        # Add correlation ID filter if provided
        if correlation_id:
            handler.addFilter(CorrelationIDFilter(correlation_id))

        logger.addHandler(handler)

        # Prevent propagation to root logger
        logger.propagate = False

    return logger


def configure_logging(correlation_id: Optional[str] = None) -> None:
    """
    Configure global logging for the application.

    Call this once at startup.

    Args:
        correlation_id: Optional correlation ID for request tracing
    """
    config = get_config()

    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(config.LOG_LEVEL)

    # Remove existing handlers
    root_logger.handlers = []

    # Add our handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())

    if correlation_id:
        handler.addFilter(CorrelationIDFilter(correlation_id))

    root_logger.addHandler(handler)

    # Log startup
    logger = get_logger(__name__, correlation_id)
    logger.info(
        f"Logging configured for {config.SERVICE_NAME} "
        f"in {config.ENVIRONMENT} environment"
    )
