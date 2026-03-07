"""FastAPI application for Strategy Service."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, generate_latest
from fastapi.responses import Response
import time

from .api import signal, health, marketplace
from .core.confidence import ConfidenceScorer
from .core.filters import SafetyFilters
from .core.regime import RegimeClassifier
from .core.strategy import StrategyEngine
from .services.signal_service import SignalService
from .services.state_manager import StateManager
from .config import (
    get_service_config,
    get_strategy_config,
    get_filter_config
)
from .utils.logging import get_logger, configure_logging

logger = get_logger(__name__)

# Prometheus metrics
signal_generation_counter = Counter(
    "strategy_signals_generated_total",
    "Total signals generated",
    ["signal_type", "symbol"]
)

signal_processing_time = Histogram(
    "strategy_signal_processing_seconds",
    "Signal processing time in seconds",
    ["symbol"]
)

filter_rejection_counter = Counter(
    "strategy_filter_rejections_total",
    "Total signals rejected by filters",
    ["filter_type", "symbol"]
)


# Global service instances
_signal_service: SignalService = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle (startup/shutdown).
    
    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("strategy_service_starting")
    
    # Initialize components
    service_config = get_service_config()
    strategy_config = get_strategy_config()
    filter_config = get_filter_config()
    
    # Create service instances
    state_manager = StateManager(
        max_history_size=service_config.max_signal_history_size,
        max_atr_size=service_config.max_atr_history_size,
        max_volume_size=service_config.max_volume_history_size
    )
    
    confidence_scorer = ConfidenceScorer()
    
    safety_filters = SafetyFilters(
        config=filter_config,
        state_manager=state_manager
    )
    
    regime_classifier = RegimeClassifier(strategy_config=strategy_config, filter_config=filter_config)
    
    strategy_engine = StrategyEngine(config=strategy_config)
    
    global _signal_service
    _signal_service = SignalService(
        regime_classifier=regime_classifier,
        strategy_engine=strategy_engine,
        confidence_scorer=confidence_scorer,
        safety_filters=safety_filters,
        state_manager=state_manager,
        config=service_config
    )
    
    # Register signal service with API
    signal.set_signal_service(_signal_service)
    
    logger.info(
        "strategy_service_started",
        version=service_config.strategy_version,
        port=service_config.port
    )
    
    yield  # Application runs here
    
    # Shutdown
    logger.info("strategy_service_shutting_down")


def create_app() -> FastAPI:
    """Create and configure FastAPI application.
    
    Returns:
        Configured FastAPI application instance
    """
    # Configure logging
    configure_logging()
    
    # Create app with lifespan management
    app = FastAPI(
        title="Strategy Service",
        description="Phase 3: Trading Signal Generation",
        version="1.0.0",
        lifespan=lifespan
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add request timing middleware
    @app.middleware("http")
    async def add_process_time_header(request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        return response
    
    # Include routers
    app.include_router(signal.router)
    app.include_router(health.router)
    app.include_router(marketplace.router)
    
    # Metrics endpoint
    @app.get(
        "/metrics",
        summary="Prometheus metrics",
        description="Expose metrics in Prometheus format"
    )
    async def metrics():
        """Expose Prometheus metrics.
        
        Returns:
            Prometheus format metrics
        """
        return Response(
            content=generate_latest(),
            media_type="text/plain"
        )
    
    # Root endpoint
    @app.get(
        "/",
        summary="API information",
        description="Get API information"
    )
    async def root():
        """Get API information.
        
        Returns:
            API information dictionary
        """
        config = get_service_config()
        return {
            "service": "strategy-service",
            "version": config.strategy_version,
            "api_version": config.api_version,
            "status": "operational"
        }
    
    logger.info("strategy_service_app_created")
    return app


# Create application instance
app = create_app()

if __name__ == "__main__":
    import uvicorn
    # Port 8001 - Strategy Service (as defined in docker-compose.yml)
    uvicorn.run(app, host="0.0.0.0", port=8001)