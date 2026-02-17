"""
Phase 0 Shutdown Lifecycle

Run on application shutdown.
"""

from ..core.config import get_config
from ..core.logging import get_logger


async def shutdown_event() -> None:
    """
    Run on FastAPI shutdown.

    - Graceful exit
    - Log shutdown
    """
    config = get_config()
    logger = get_logger(__name__)

    logger.info(
        f"Shutting down {config.SERVICE_NAME} in {config.ENVIRONMENT} environment"
    )
