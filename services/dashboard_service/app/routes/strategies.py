"""Strategy Performance & Control Routes."""

import logging
from typing import List
from fastapi import APIRouter, Depends, Header, HTTPException, Body
from sqlalchemy.orm import Session
from datetime import datetime

from app.schemas import (
    StrategyPerformanceResponse, 
    StrategiesListResponse,
    StrategyControlRequest,
    StrategyControlResponse,
    StrategyAllocationRequest,
    StrategyRiskProfileRequest,
    StrategyAIToggleRequest
)
from app.dependencies import get_db, get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/strategies", tags=["strategies"])

# ========================================================================
# STRATEGY PERFORMANCE ENDPOINTS
# ========================================================================

@router.get("/performance", response_model=StrategiesListResponse)
async def get_strategies_performance(
    enabled_only: bool = False,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get strategy performance metrics.
    
    Args:
        enabled_only: Return only enabled strategies
        authorization: Bearer token
        db: Database session
    
    Returns:
        List of strategies with performance metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from strategy service
        strategies = [
            StrategyPerformanceResponse(
                strategy_id="strategy_001",
                name="Mean Reversion Bot",
                enabled=True,
                allocation_percent=30.0,
                total_trades=156,
                total_pnl=12500.00,
                win_rate=62.5,
                sharpe_ratio=1.85,
                max_drawdown=-8.5,
                ai_enabled=True,
                last_trade="2024-01-15T14:32:00Z"
            ),
            StrategyPerformanceResponse(
                strategy_id="strategy_002",
                name="Momentum Tracker",
                enabled=True,
                allocation_percent=25.0,
                total_trades=89,
                total_pnl=8750.00,
                win_rate=58.0,
                sharpe_ratio=1.42,
                max_drawdown=-12.3,
                ai_enabled=False,
                last_trade="2024-01-15T13:15:00Z"
            ),
            StrategyPerformanceResponse(
                strategy_id="strategy_003",
                name="Volatility Harvester",
                enabled=False,
                allocation_percent=15.0,
                total_trades=42,
                total_pnl=3200.00,
                win_rate=55.0,
                sharpe_ratio=0.95,
                max_drawdown=-15.8,
                ai_enabled=True,
                last_trade="2024-01-14T16:45:00Z"
            )
        ]
        
        if enabled_only:
            strategies = [s for s in strategies if s.enabled]
        
        total_pnl = sum(s.total_pnl for s in strategies)
        avg_win_rate = sum(s.win_rate for s in strategies) / len(strategies) if strategies else 0
        
        return StrategiesListResponse(
            strategies=strategies,
            total_strategies=len(strategies),
            enabled_strategies=sum(1 for s in strategies if s.enabled),
            total_pnl=total_pnl,
            avg_win_rate=avg_win_rate
        )
    
    except Exception as e:
        logger.error(f"Error getting strategies: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get strategies")


@router.get("/{strategy_id}/performance", response_model=StrategyPerformanceResponse)
async def get_strategy_performance(
    strategy_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get specific strategy performance.
    
    Args:
        strategy_id: Strategy ID
        authorization: Bearer token
        db: Database session
    
    Returns:
        Strategy performance details
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from strategy service
        strategy = StrategyPerformanceResponse(
            strategy_id=strategy_id,
            name="Mean Reversion Bot",
            enabled=True,
            allocation_percent=30.0,
            total_trades=156,
            total_pnl=12500.00,
            win_rate=62.5,
            sharpe_ratio=1.85,
            max_drawdown=-8.5,
            ai_enabled=True,
            last_trade="2024-01-15T14:32:00Z"
        )
        
        return strategy
    
    except Exception as e:
        logger.error(f"Error getting strategy {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get strategy")


# ========================================================================
# STRATEGY CONTROL ENDPOINTS (MUTATIONS)
# ========================================================================

@router.post("/{strategy_id}/toggle", response_model=StrategyControlResponse)
async def toggle_strategy(
    strategy_id: str,
    request: StrategyControlRequest = Body(...),
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Enable or disable a strategy.
    
    Args:
        strategy_id: Strategy ID
        request: Toggle request {enabled: bool}
        authorization: Bearer token
        db: Database session
    
    Returns:
        Strategy control response
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verify user owns strategy (TODO: actual verification)
    
    try:
        # TODO: 
        # 1. Emit StrategyToggled event to event bus
        # 2. Update strategy state in db
        # 3. If disabling: close all open positions for this strategy or mark for graceful exit
        # 4. Return confirmation
        
        return StrategyControlResponse(
            strategy_id=strategy_id,
            action="toggle",
            previous_state={"enabled": not request.enabled},
            new_state={"enabled": request.enabled},
            timestamp=datetime.utcnow(),
            event_id=f"event_{strategy_id}_{datetime.utcnow().timestamp()}"
        )
    
    except Exception as e:
        logger.error(f"Error toggling strategy {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to toggle strategy")


@router.post("/{strategy_id}/allocation", response_model=StrategyControlResponse)
async def update_strategy_allocation(
    strategy_id: str,
    request: StrategyAllocationRequest = Body(...),
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Update capital allocation for a strategy.
    
    Args:
        strategy_id: Strategy ID
        request: Allocation request {allocation_percent: float}
        authorization: Bearer token
        db: Database session
    
    Returns:
        Strategy control response
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Validate allocation percent
    if not (0 <= request.allocation_percent <= 100):
        raise HTTPException(status_code=400, detail="allocation_percent must be 0-100")
    
    # TODO: Verify total allocation across all strategies doesn't exceed 100%
    
    try:
        # TODO:
        # 1. Emit StrategyAllocationUpdated event
        # 2. Update allocation in strategy service
        # 3. Update wallet reserved amounts if needed
        # 4. Return confirmation
        
        return StrategyControlResponse(
            strategy_id=strategy_id,
            action="allocation",
            previous_state={"allocation_percent": 30.0},  # TODO: get actual previous
            new_state={"allocation_percent": request.allocation_percent},
            timestamp=datetime.utcnow(),
            event_id=f"event_{strategy_id}_{datetime.utcnow().timestamp()}"
        )
    
    except Exception as e:
        logger.error(f"Error updating allocation for {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update allocation")


@router.post("/{strategy_id}/risk-profile", response_model=StrategyControlResponse)
async def update_strategy_risk_profile(
    strategy_id: str,
    request: StrategyRiskProfileRequest = Body(...),
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Update risk profile for a strategy.
    
    Args:
        strategy_id: Strategy ID
        request: Risk profile request {risk_level: 'LOW' | 'MEDIUM' | 'HIGH'}
        authorization: Bearer token
        db: Database session
    
    Returns:
        Strategy control response
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Validate risk level
    valid_levels = {"LOW", "MEDIUM", "HIGH"}
    if request.risk_level not in valid_levels:
        raise HTTPException(status_code=400, detail=f"risk_level must be one of {valid_levels}")
    
    try:
        # TODO:
        # 1. Emit StrategyRiskProfileUpdated event
        # 2. Update risk parameters (max_drawdown, position_size, leverage)
        # 3. Close or adjust positions if needed
        # 4. Return confirmation
        
        return StrategyControlResponse(
            strategy_id=strategy_id,
            action="risk_profile",
            previous_state={"risk_level": "MEDIUM"},  # TODO: get actual previous
            new_state={"risk_level": request.risk_level},
            timestamp=datetime.utcnow(),
            event_id=f"event_{strategy_id}_{datetime.utcnow().timestamp()}"
        )
    
    except Exception as e:
        logger.error(f"Error updating risk profile for {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update risk profile")


@router.post("/{strategy_id}/ai-toggle", response_model=StrategyControlResponse)
async def toggle_strategy_ai(
    strategy_id: str,
    request: StrategyAIToggleRequest = Body(...),
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Enable or disable AI-powered trading for a strategy.
    
    Args:
        strategy_id: Strategy ID
        request: AI toggle request {ai_enabled: bool}
        authorization: Bearer token
        db: Database session
    
    Returns:
        Strategy control response
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO:
        # 1. Emit StrategyAIToggled event
        # 2. Update strategy AI config
        # 3. If disabling: switch to rule-based mode, notify user
        # 4. If enabling: load AI model, verify inference latency OK
        # 5. Return confirmation
        
        return StrategyControlResponse(
            strategy_id=strategy_id,
            action="ai_toggle",
            previous_state={"ai_enabled": not request.ai_enabled},
            new_state={"ai_enabled": request.ai_enabled},
            timestamp=datetime.utcnow(),
            event_id=f"event_{strategy_id}_{datetime.utcnow().timestamp()}"
        )
    
    except Exception as e:
        logger.error(f"Error toggling AI for {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to toggle AI")
