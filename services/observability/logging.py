"""Structured JSON logging with context propagation."""

import json
import logging
import sys
import uuid
from datetime import datetime
from typing import Any, Dict, Optional


class StructuredLogger:
    """Structured JSON logger with context support."""

    def __init__(self, name: str):
        """Initialize structured logger.

        Args:
            name: Logger name.
        """
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        # Remove default handlers
        self.logger.handlers.clear()

        # Add JSON handler to stdout
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter("%(message)s")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

        # Context variables
        self.trace_id = str(uuid.uuid4())
        self.span_id = str(uuid.uuid4())

    def set_trace_context(self, trace_id: str, span_id: str) -> None:
        """Set trace context.

        Args:
            trace_id: Trace identifier.
            span_id: Span identifier.
        """
        self.trace_id = trace_id
        self.span_id = span_id

    def _format_log(
        self,
        level: str,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> str:
        """Format log as JSON.

        Args:
            level: Log level.
            message: Log message.
            context: Additional context dictionary.
            **kwargs: Additional key-value pairs.

        Returns:
            JSON formatted log string.
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level,
            "logger": self.name,
            "message": message,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
        }

        # Add context if provided
        if context:
            log_entry.update(context)

        # Add kwargs
        log_entry.update(kwargs)

        return json.dumps(log_entry)

    def debug(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> None:
        """Log debug message."""
        self.logger.debug(self._format_log("DEBUG", message, context, **kwargs))

    def info(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> None:
        """Log info message."""
        self.logger.info(self._format_log("INFO", message, context, **kwargs))

    def warning(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> None:
        """Log warning message."""
        self.logger.warning(self._format_log("WARNING", message, context, **kwargs))

    def error(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        exception: Optional[Exception] = None,
        **kwargs
    ) -> None:
        """Log error message."""
        if exception:
            kwargs["exception_type"] = exception.__class__.__name__
            kwargs["exception_message"] = str(exception)
        self.logger.error(self._format_log("ERROR", message, context, **kwargs))

    def critical(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> None:
        """Log critical message."""
        self.logger.critical(self._format_log("CRITICAL", message, context, **kwargs))


# Global logger instance
_default_logger = None


def get_logger(name: str) -> StructuredLogger:
    """Get or create structured logger.

    Args:
        name: Logger name.

    Returns:
        StructuredLogger instance.
    """
    return StructuredLogger(name)
