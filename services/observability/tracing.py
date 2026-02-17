"""Distributed tracing context propagation."""

import uuid
from typing import Dict, Optional


class TracingContext:
    """Distributed tracing context."""

    def __init__(
        self,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
    ):
        """Initialize tracing context.

        Args:
            trace_id: Trace identifier. Generates if not provided.
            span_id: Span identifier. Generates if not provided.
            parent_span_id: Parent span identifier.
        """
        self.trace_id = trace_id or str(uuid.uuid4())
        self.span_id = span_id or str(uuid.uuid4())
        self.parent_span_id = parent_span_id

    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> "TracingContext":
        """Create tracing context from HTTP headers.

        Args:
            headers: HTTP headers dictionary.

        Returns:
            TracingContext instance.
        """
        trace_id = headers.get("X-Trace-ID")
        span_id = headers.get("X-Span-ID")
        parent_span_id = headers.get("X-Parent-Span-ID")

        return cls(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
        )

    def to_headers(self) -> Dict[str, str]:
        """Convert tracing context to HTTP headers.

        Returns:
            Dictionary of HTTP headers.
        """
        headers = {
            "X-Trace-ID": self.trace_id,
            "X-Span-ID": self.span_id,
        }
        if self.parent_span_id:
            headers["X-Parent-Span-ID"] = self.parent_span_id
        return headers

    def child_span(self) -> "TracingContext":
        """Create child span context.

        Returns:
            New TracingContext with same trace_id but new span_id.
        """
        return TracingContext(
            trace_id=self.trace_id,
            span_id=str(uuid.uuid4()),
            parent_span_id=self.span_id,
        )

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"TracingContext(trace_id={self.trace_id}, "
            f"span_id={self.span_id}, parent={self.parent_span_id})"
        )


def setup_tracing(service_name: str) -> TracingContext:
    """Setup tracing for a service.

    Args:
        service_name: Name of the service.

    Returns:
        TracingContext instance.
    """
    ctx = TracingContext()
    return ctx
