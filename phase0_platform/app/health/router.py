"""
Phase 0 Health Endpoint

GET /health returns service status.
Used by Docker, Kubernetes, load balancers.
"""

from typing import Dict, Any
from datetime import datetime

from ..core.config import get_config
from ..utils.time import get_current_time_utc, elapsed_s, utc_iso8601_no_microseconds
from ..core.constants import HEALTH_STATUS_OK


# Global start time for uptime calculation
_start_time: datetime = get_current_time_utc()


def reset_start_time() -> None:
    """Reset start time (for testing)."""
    global _start_time
    _start_time = get_current_time_utc()


def get_health() -> Dict[str, Any]:
    """
    Get health status.

    Returns:
        Health status dict with:
        - status: "ok", "degraded", or "error"
        - service: service name
        - uptime_seconds: seconds since startup
        - timestamp: ISO8601 timestamp
    """
    config = get_config()
    now = get_current_time_utc()

    return {
        "status": HEALTH_STATUS_OK,
        "service": config.SERVICE_NAME,
        "environment": config.ENVIRONMENT,
        "uptime_seconds": int(elapsed_s(_start_time, now)),
        "timestamp": utc_iso8601_no_microseconds(now),
    }


def create_health_router():
    """
    Create health router for FastAPI.

    Returns:
        APIRouter with /health and /health/live endpoints
    """
    from fastapi import APIRouter

    router = APIRouter(tags=["health"])

    @router.get("/health")
    async def health() -> Dict[str, Any]:
        """Health check endpoint."""
        return get_health()

    @router.get("/health/live")
    async def health_live() -> Dict[str, Any]:
        """Liveness check (is service responding?)."""
        return get_health()

    @router.get("/health/ready")
    async def health_ready() -> Dict[str, Any]:
        """Readiness check (is service ready for traffic?)."""
        return get_health()

    return router
