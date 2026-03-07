"""Live Strategy Execution Engine - Phase 9

Institutional-grade production engine for real-time strategy execution.

Features:
- Async, non-blocking execution
- Per-user isolation
- Multiple concurrent strategies
- Horizontal scalability
- Risk validation
- Audit logging
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys
from pathlib import Path
from typing import Dict, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.insert(0, notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logger.warning("Notification service not available")
    notification_client = None


# Global execution engine instance
_execution_engine: Optional['StrategyExecutor'] = None


def get_execution_engine() -> 'StrategyExecutor':
    """Get global execution engine instance."""
    if _execution_engine is None:
        raise RuntimeError("Execution engine not initialized")
    return _execution_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan handler."""
    global _execution_engine
    try:
        from app.engine.executor import StrategyExecutor
        from app.db.database import init_database
        
        # Initialize database
        await init_database()
        
        # Initialize execution engine
        _execution_engine = StrategyExecutor()
        logger.info("Live Strategy Execution Engine started")
        
        yield
        
        # Cleanup
        if _execution_engine:
            await _execution_engine.shutdown()
        logger.info("Live Strategy Execution Engine stopped")
        
    except Exception as e:
        logger.error(f"Lifespan error: {e}")
        raise


app = FastAPI(
    title="Live Strategy Execution Engine",
    description="Phase 9: Real-time strategy execution with order simulation",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add lifespan
app._lifespan_handler = lifespan


# Health endpoints
@app.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "live_execution_engine",
        "version": "1.0.0"
    }


@app.get("/health/live")
async def health_live():
    """Liveness check."""
    return {"status": "alive", "service": "live_execution_engine"}


@app.get("/health/ready")
async def health_ready():
    """Readiness check."""
    try:
        engine = get_execution_engine()
        return {
            "status": "ready",
            "service": "live_execution_engine",
            "executor_ready": engine is not None
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")


# Import routes
try:
    from app.api.routes import router
    app.include_router(router, prefix="/api/v1")
except ImportError as e:
    logger.warning(f"Could not import routes: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8016,
        loop="uvloop"
    )
