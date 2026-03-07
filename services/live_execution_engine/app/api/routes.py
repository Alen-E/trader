"""API Routes for Live Execution Engine."""

from fastapi import APIRouter, HTTPException
from typing import Dict, Optional, List
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/strategies/start")
async def start_strategy(
    user_id: str,
    strategy_id: str,
    config: Dict
):
    """Start a strategy for a user."""
    from app.main import get_execution_engine
    
    try:
        engine = get_execution_engine()
        success = await engine.start_strategy(user_id, strategy_id, config)
        
        if success:
            return {"status": "started", "user_id": user_id, "strategy_id": strategy_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to start strategy")
    
    except Exception as e:
        logger.error(f"Error starting strategy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/strategies/stop")
async def stop_strategy(user_id: str, strategy_id: str):
    """Stop a strategy."""
    from app.main import get_execution_engine
    
    try:
        engine = get_execution_engine()
        success = await engine.stop_strategy(user_id, strategy_id)
        
        if success:
            return {"status": "stopped", "user_id": user_id, "strategy_id": strategy_id}
        else:
            raise HTTPException(status_code=400, detail="Failed to stop strategy")
    
    except Exception as e:
        logger.error(f"Error stopping strategy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/strategies/active")
async def get_active_strategies(user_id: str):
    """Get active strategies for user."""
    from app.main import get_execution_engine
    
    try:
        engine = get_execution_engine()
        strategies = await engine.get_active_strategies(user_id)
        return {"user_id": user_id, "strategies": strategies}
    
    except Exception as e:
        logger.error(f"Error getting strategies: {e}")
        raise HTTPException(status_code=500, detail=str(e))
