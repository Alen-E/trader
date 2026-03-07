"""Dashboard Overview Routes."""

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.schemas import OverviewResponse
from app.dependencies import get_db, get_current_user, enforce_rbac

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])

# ========================================================================
# OVERVIEW ENDPOINT
# ========================================================================

@router.get("/overview", response_model=OverviewResponse)
async def get_dashboard_overview(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get dashboard overview with balance and PnL summary.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        OverviewResponse with balance and performance metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # Query user's wallet from wallet service
        # Get total balance from ledger
        total_balance = 50000.00  # TODO: Query from wallet service
        available_balance = 45000.00  # TODO: Query from ledger
        
        # Get PnL from accounting service
        unrealized_pnl = 2500.00  # TODO: Query from accounting service
        realized_pnl = 1000.00
        
        # Get fees from fee service
        fees_paid = 300.00  # TODO: Query from fee service
        
        # Get HWM from fee service
        high_water_mark = 50000.00  # TODO: Query from fee service
        
        return OverviewResponse(
            total_balance=total_balance,
            available_balance=available_balance,
            unrealized_pnl=unrealized_pnl,
            realized_pnl=realized_pnl,
            fees_paid=fees_paid,
            high_water_mark=high_water_mark,
            last_updated=datetime.utcnow()
        )
    
    except Exception as e:
        logger.error(f"Error getting dashboard overview: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard overview")


@router.get("/overview/detailed", response_model=dict)
async def get_dashboard_overview_detailed(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get detailed dashboard with all metrics.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Detailed overview including positions, strategies, risk
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        overview = await get_dashboard_overview(authorization, db)
        
        return {
            "balance": {
                "total": overview.total_balance,
                "available": overview.available_balance,
                "locked": overview.total_balance - overview.available_balance
            },
            "performance": {
                "unrealized_pnl": overview.unrealized_pnl,
                "realized_pnl": overview.realized_pnl,
                "total_pnl": overview.unrealized_pnl + overview.realized_pnl,
                "fees_paid": overview.fees_paid,
                "net_performance": (overview.unrealized_pnl + overview.realized_pnl) - overview.fees_paid
            },
            "last_updated": overview.last_updated
        }
    
    except Exception as e:
        logger.error(f"Error getting detailed dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get detailed dashboard")
