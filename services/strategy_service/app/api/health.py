"""Health check endpoints for Kubernetes and monitoring."""
from fastapi import APIRouter, status

from app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Liveness probe",
    description="Basic health check for service availability",
    status_code=status.HTTP_200_OK
)
async def health_check() -> dict:
    """Simple health check endpoint.
    
    Returns:
        Status dictionary indicating service is alive
    """
    logger.debug("health_check_request")
    return {
        "status": "healthy",
        "service": "strategy-service"
    }


@router.get(
    "/healthz",
    summary="Kubernetes health check",
    description="Kubernetes-style liveness probe",
    status_code=status.HTTP_200_OK
)
async def healthz() -> dict:
    """Kubernetes-style health check endpoint.
    
    Used by Kubernetes liveness and readiness probes.
    
    Returns:
        Status dictionary
    """
    logger.debug("healthz_probe_request")
    return {
        "ok": True
    }
