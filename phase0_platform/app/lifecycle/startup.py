"""
Phase 0 Startup Lifecycle

Run on application startup.
"""

from ..core.config import get_config
from ..core.logging import get_logger, configure_logging
from ..utils.ids import generate_correlation_id


async def startup_event() -> None:
    """
    Run on FastAPI startup.

    - Load config
    - Initialize logging
    - Validate environment
    """
    config = get_config()
    correlation_id = generate_correlation_id()

    # Configure logging
    configure_logging(correlation_id)
    logger = get_logger(__name__, correlation_id)

    # Log startup
    logger.info(
        f"Starting {config.SERVICE_NAME} in {config.ENVIRONMENT} environment"
    )

    # Log configuration (safe values only)
    logger.info(
        f"Configuration: "
        f"LOG_LEVEL={config.LOG_LEVEL}, "
        f"TIMEZONE={config.TIMEZONE}, "
        f"ENABLE_LIVE_TRADING={config.ENABLE_LIVE_TRADING}"
    )

    logger.info(f"Service ready to accept requests")
