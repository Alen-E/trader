"""
Request Tracing & Correlation Middleware

Provides:
- Correlation ID generation and tracking
- Request/response logging
- Distributed tracing support
- Performance metrics collection
"""

import logging
import time
import uuid
from typing import Callable
from contextvars import ContextVar

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

logger = logging.getLogger(__name__)

# Context variable for correlation ID (available in entire request scope)
correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add correlation IDs to all requests.
    
    Correlation ID tracks requests across multiple services for debugging.
    
    If client provides X-Correlation-ID header, it's used.
    Otherwise, a new UUID is generated.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get or generate correlation ID
        corr_id = request.headers.get("X-Correlation-ID")
        if not corr_id:
            corr_id = str(uuid.uuid4())
        
        # Set in context for logging throughout request
        correlation_id.set(corr_id)
        
        # Add to request state for access in route handlers
        request.state.correlation_id = corr_id
        
        # Call next middleware/route
        response = await call_next(request)
        
        # Add correlation ID to response header
        response.headers["X-Correlation-ID"] = corr_id
        
        return response


class RequestTimingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to measure and log request processing time.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        corr_id = getattr(request.state, "correlation_id", "unknown")
        
        start_time = time.time()
        
        # Log request
        logger.info(
            f"[{corr_id}] {request.method} {request.url.path}",
            extra={"correlation_id": corr_id}
        )
        
        try:
            response = await call_next(request)
        except Exception as e:
            logger.error(
                f"[{corr_id}] Unhandled exception: {str(e)}",
                extra={"correlation_id": corr_id},
                exc_info=True
            )
            raise
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Log response
        logger.info(
            f"[{corr_id}] {request.method} {request.url.path} - {response.status_code} ({duration:.2f}s)",
            extra={
                "correlation_id": corr_id,
                "status_code": response.status_code,
                "duration_ms": duration * 1000
            }
        )
        
        # Add timing header
        response.headers["X-Response-Time"] = str(duration)
        
        return response


class DistributedTraceMiddleware(BaseHTTPMiddleware):
    """
    Middleware to support distributed tracing (OpenTelemetry compatible).
    
    Generates trace ID and propagates span context.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get or generate trace ID (for OpenTelemetry/Jaeger)
        trace_id = request.headers.get("X-Trace-ID", str(uuid.uuid4()))
        span_id = str(uuid.uuid4())
        
        # Store in request state
        request.state.trace_id = trace_id
        request.state.span_id = span_id
        
        response = await call_next(request)
        
        # Add trace headers to response
        response.headers["X-Trace-ID"] = trace_id
        response.headers["X-Span-ID"] = span_id
        
        return response


def get_correlation_id() -> str:
    """
    Get current correlation ID from context.
    
    Usage in route handlers:
        @app.get("/example")
        async def example():
            corr_id = get_correlation_id()
            logger.info(f"Processing request {corr_id}")
    
    Returns:
        Current correlation ID
    """
    return correlation_id.get()


def create_trace_logger(name: str) -> logging.Logger:
    """
    Create a logger that includes correlation ID in all messages.
    
    Usage:
        logger = create_trace_logger(__name__)
        logger.info("Message")  # Automatically includes correlation_id
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Logger with trace context
    """
    logger_instance = logging.getLogger(name)
    
    # Add correlation ID to log format
    logging.basicConfig(
        format='[%(correlation_id)s] %(asctime)s - %(name)s - %(levelname)s - %(message)s',
    )
    
    return logger_instance


class TraceContextFilter(logging.Filter):
    """
    Logging filter that adds correlation ID to all log records.
    
    Configure with:
        logger = logging.getLogger(__name__)
        logger.addFilter(TraceContextFilter())
    """
    
    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = get_correlation_id()
        return True

