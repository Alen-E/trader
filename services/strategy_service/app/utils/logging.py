"""Structured logging setup for Strategy Service."""
import structlog
import logging
import sys


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structured logging with JSON output.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        level=getattr(logging, log_level.upper()),
        stream=sys.stdout
    )
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured logging with JSON output.
    
    Deprecated: Use configure_logging instead.
    
    Args:
        log_level: Logging level
    """
    configure_logging(log_level)


def get_logger(name: str = __name__):
    """Get a logger instance.
    
    Args:
        name: Logger name (typically module __name__)
        
    Returns:
        Structlog logger instance
    """
    return structlog.get_logger(name)
