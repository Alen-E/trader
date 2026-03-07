"""Trade History Routes."""

import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.schemas import TradeResponse, TradeHistoryResponse
from app.dependencies import get_db, get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/trades", tags=["trades"])

# ========================================================================
# TRADE HISTORY ENDPOINTS
# ========================================================================

@router.get("", response_model=TradeHistoryResponse)
async def get_trades(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    strategy_id: Optional[str] = None,
    symbol: Optional[str] = None,
    status: Optional[str] = Query(None, regex="^(OPEN|CLOSED|CANCELLED)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get trade history with pagination and filtering.
    
    Args:
        skip: Number of records to skip (pagination)
        limit: Number of records to return (max 100)
        strategy_id: Filter by strategy
        symbol: Filter by trading pair (e.g., BTC/USD)
        status: Filter by trade status
        start_date: Filter by start date (ISO format)
        end_date: Filter by end date (ISO format)
        authorization: Bearer token
        db: Database session
    
    Returns:
        Paginated trade history
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution service
        # Implement filters:
        # - strategy_id
        # - symbol
        # - status (OPEN, CLOSED, CANCELLED)
        # - date range (start_date, end_date)
        # - pagination (skip, limit)
        
        trades = [
            TradeResponse(
                trade_id="trade_001",
                symbol="BTC/USD",
                side="LONG",
                entry_price=45000.00,
                exit_price=46000.00,
                size=0.5,
                pnl=500.00,
                strategy_id="strategy_001",
                timestamp="2024-01-15T14:32:00Z",
                status="CLOSED"
            ),
            TradeResponse(
                trade_id="trade_002",
                symbol="ETH/USD",
                side="SHORT",
                entry_price=2550.00,
                exit_price=2500.00,
                size=2.0,
                pnl=100.00,
                strategy_id="strategy_002",
                timestamp="2024-01-15T13:15:00Z",
                status="CLOSED"
            ),
            TradeResponse(
                trade_id="trade_003",
                symbol="BTC/USD",
                side="LONG",
                entry_price=45500.00,
                exit_price=None,
                size=1.0,
                pnl=500.00,  # Unrealized
                strategy_id="strategy_001",
                timestamp="2024-01-15T12:00:00Z",
                status="OPEN"
            )
        ]
        
        # Apply filters
        if strategy_id:
            trades = [t for t in trades if t.strategy_id == strategy_id]
        
        if symbol:
            trades = [t for t in trades if t.symbol == symbol]
        
        if status:
            trades = [t for t in trades if t.status == status]
        
        # Get total before pagination
        total = len(trades)
        
        # Apply pagination
        trades = trades[skip:skip+limit]
        
        closed_trades = [t for t in trades if t.status == "CLOSED"]
        total_pnl = sum(t.pnl for t in closed_trades)
        win_rate = (len([t for t in closed_trades if t.pnl > 0]) / len(closed_trades) * 100) if closed_trades else 0
        
        return TradeHistoryResponse(
            trades=trades,
            total=total,
            skip=skip,
            limit=limit,
            total_pnl=total_pnl,
            win_rate=win_rate,
            closed_count=sum(1 for t in trades if t.status == "CLOSED"),
            open_count=sum(1 for t in trades if t.status == "OPEN")
        )
    
    except Exception as e:
        logger.error(f"Error getting trades: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get trades")


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(
    trade_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get specific trade details.
    
    Args:
        trade_id: Trade ID
        authorization: Bearer token
        db: Database session
    
    Returns:
        Trade details
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution service
        trade = TradeResponse(
            trade_id=trade_id,
            symbol="BTC/USD",
            side="LONG",
            entry_price=45000.00,
            exit_price=46000.00,
            size=0.5,
            pnl=500.00,
            strategy_id="strategy_001",
            timestamp="2024-01-15T14:32:00Z",
            status="CLOSED"
        )
        
        return trade
    
    except Exception as e:
        logger.error(f"Error getting trade {trade_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get trade")


@router.get("/summary/daily", response_model=dict)
async def get_daily_trade_summary(
    days: int = Query(30, ge=1, le=365),
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get trade summary by day for last N days.
    
    Args:
        days: Number of days to include
        authorization: Bearer token
        db: Database session
    
    Returns:
        Daily trade metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution service
        # Generate daily summary:
        # - Number of trades per day
        # - Daily PnL
        # - Number of wins/losses
        # - Largest win/loss
        
        summary = {
            "days": days,
            "total_trades": 156,
            "avg_trades_per_day": 5.2,
            "total_pnl": 12500.00,
            "avg_daily_pnl": 416.67,
            "best_day_pnl": 2500.00,
            "worst_day_pnl": -800.00,
            "win_days": 22,
            "loss_days": 8,
            "breakeven_days": 0,
            "consecutive_wins": 5
        }
        
        return summary
    
    except Exception as e:
        logger.error(f"Error getting daily trade summary: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get trade summary")


@router.get("/statistics/monthly", response_model=dict)
async def get_monthly_statistics(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get monthly trading statistics.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Monthly statistics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution service
        stats = {
            "month": "2024-01",
            "total_trades": 156,
            "profitable_trades": 98,
            "losing_trades": 58,
            "total_pnl": 12500.00,
            "gross_profit": 15200.00,
            "gross_loss": -2700.00,
            "profit_factor": 5.63,
            "largest_win": 2500.00,
            "largest_loss": -800.00,
            "avg_win": 155.10,
            "avg_loss": -46.55,
            "win_rate": 62.82
        }
        
        return stats
    
    except Exception as e:
        logger.error(f"Error getting monthly statistics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")
