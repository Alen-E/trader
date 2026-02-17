"""Structured logging for chaos testing."""

import json
import logging
from datetime import datetime
from enum import Enum
from typing import Any


class LogLevel(Enum):
    """Log severity levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class ChaosLogger:
    """Structured logger for chaos testing with JSON output."""

    def __init__(self, name: str):
        """Initialize logger.

        Args:
            name: Logger name for identification
        """
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _log(self, level: LogLevel, message: str, **context: Any) -> None:
        """Log structured message with context.

        Args:
            level: Log level
            message: Log message
            **context: Additional context fields
        """
        # Convert context values to JSON-serializable format
        safe_context = {}
        for k, v in context.items():
            if hasattr(v, '__class__') and hasattr(v.__class__, '__name__'):
                if v.__class__.__name__ == 'Decimal':
                    safe_context[k] = float(v)
                else:
                    safe_context[k] = str(v)
            else:
                safe_context[k] = v

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level.value,
            "logger": self.name,
            "message": message,
            **safe_context,
        }

        log_method = getattr(self.logger, level.value.lower())
        log_method(json.dumps(log_entry))

    def debug(self, message: str, **context: Any) -> None:
        """Log debug message."""
        self._log(LogLevel.DEBUG, message, **context)

    def info(self, message: str, **context: Any) -> None:
        """Log info message."""
        self._log(LogLevel.INFO, message, **context)

    def warning(self, message: str, **context: Any) -> None:
        """Log warning message."""
        self._log(LogLevel.WARNING, message, **context)

    def error(self, message: str, **context: Any) -> None:
        """Log error message."""
        self._log(LogLevel.ERROR, message, **context)

    def critical(self, message: str, **context: Any) -> None:
        """Log critical message."""
        self._log(LogLevel.CRITICAL, message, **context)
