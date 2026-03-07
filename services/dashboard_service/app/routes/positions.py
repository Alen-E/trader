"""Open Positions Routes."""

import logging
from typing import List
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.schemas import PositionResponse, PositionsListResponse
from app.dependencies import get_db, get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/positions", tags=["positions"])

# ========================================================================
# POSITIONS ENDPOINTS
# ========================================================================

@router.get("", response_model=PositionsListResponse)
async def get_positions(
    strategy_id: str = None,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get user's open trading positions.
    
    Args:
        strategy_id: Filter by strategy (optional)
        authorization: Bearer token
        db: Database session
    
    Returns:
        List of open positions
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution service
        positions = [
            PositionResponse(
                symbol="BTC/USD",
                side="LONG",
                size=0.5,
                entry_price=45000.00,
                current_price=46000.00,
                unrealized_pnl=500.00,
                unrealized_pnl_pct=2.22,
                strategy_id="strategy_001",
                risk_level="MEDIUM",
                open_time="2024-01-15T09:00:00Z"
            ),
            PositionResponse(
                symbol="ETH/USD",
                side="LONG",
                size=5.0,
                entry_price=2500.00,
                current_price=2550.00,
                unrealized_pnl=250.00,
                unrealized_pnl_pct=2.0,
                strategy_id="strategy_002",
                risk_level="LOW",
                open_time="2024-01-15T08:30:00Z"
            )
        ]
        
        total_unrealized_pnl = sum(p.unrealized_pnl for p in positions)
        
        return PositionsListResponse(
            positions=positions,
            total_unrealized_pnl=total_unrealized_pnl,
            total_positions=len(positions)
        )
    
    except Exception as e:
        logger.error(f"Error getting positions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get positions")


@router.get("/{position_id}", response_model=PositionResponse)
async def get_position(
    position_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get specific position details.
    
    Args:
        position_id: Position ID
        authorization: Bearer token
        db: Database session
    
    Returns:
        Position details
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution service
        position = PositionResponse(
            symbol="BTC/USD",
            side="LONG",
            size=0.5,
            entry_price=45000.00,
            current_price=46000.00,
            unrealized_pnl=500.00,
            unrealized_pnl_pct=2.22,
            strategy_id="strategy_001",
            risk_level="MEDIUM",
            open_time="2024-01-15T09:00:00Z"
        )
        
        return position
    
    except Exception as e:
        logger.error(f"Error getting position {position_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get position")


@router.get("/summary/metrics", response_model=dict)
async def get_positions_summary(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get positions summary metrics.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Summary metrics for all positions
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # Get positions
        positions_resp = await get_positions(authorization=authorization, db=db)
        
        return {
            "total_positions": positions_resp.total_positions,
            "total_unrealized_pnl": positions_resp.total_unrealized_pnl,
            "long_count": sum(1 for p in positions_resp.positions if p.side == "LONG"),
            "short_count": sum(1 for p in positions_resp.positions if p.side == "SHORT"),
            "avg_win": max((p.unrealized_pnl for p in positions_resp.positions if p.unrealized_pnl > 0), default=0),
            "avg_loss": min((p.unrealized_pnl for p in positions_resp.positions if p.unrealized_pnl < 0), default=0)
        }
    
    except Exception as e:
        logger.error(f"Error getting positions summary: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get positions summary")
