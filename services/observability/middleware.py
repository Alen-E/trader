"""FastAPI middleware for observability."""

from typing import Callable
import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from .logging import get_logger
from .tracing import TracingContext


logger = get_logger(__name__)


class TracingMiddleware(BaseHTTPMiddleware):
    """Middleware for request tracing."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with tracing.

        Args:
            request: HTTP request.
            call_next: Next middleware/handler.

        Returns:
            HTTP response.
        """
        # Extract or create tracing context
        ctx = TracingContext.from_headers(request.headers)
        
        # Inject context into state
        request.state.trace_context = ctx

        # Record request
        start_time = time.time()
        logger.info(
            f"Request: {request.method} {request.url.path}",
            context={
                "method": request.method,
                "path": request.url.path,
                "client": request.client.host if request.client else "unknown",
            },
        )

        # Process request
        response = await call_next(request)

        # Record response
        duration_ms = (time.time() - start_time) * 1000
        logger.info(
            f"Response: {response.status_code}",
            context={
                "status_code": response.status_code,
                "duration_ms": duration_ms,
                "method": request.method,
                "path": request.url.path,
            },
        )

        # Add tracing headers to response
        for key, value in ctx.to_headers().items():
            response.headers[key] = value

        return response


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for structured logging."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request/response.

        Args:
            request: HTTP request.
            call_next: Next middleware/handler.

        Returns:
            HTTP response.
        """
        response = await call_next(request)
        return response
