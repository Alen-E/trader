"""Risk Management Metrics Routes."""

import logging
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.schemas import RiskMetricsResponse
from app.dependencies import get_db, get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/risk", tags=["risk"])

# ========================================================================
# RISK METRICS ENDPOINTS
# ========================================================================

@router.get("/metrics", response_model=RiskMetricsResponse)
async def get_risk_metrics(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get comprehensive risk metrics and alerts.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Risk metrics and status
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO:
        # 1. Query daily loss limit from risk service
        # 2. Query current daily loss from accounting service
        # 3. Query margin usage from wallet service
        # 4. Query liquidation buffer from exchange adapter
        # 5. Query portfolio leverage
        # 6. Determine risk level based on metrics
        
        metrics = RiskMetricsResponse(
            daily_loss_used=1500.00,
            daily_loss_limit=5000.00,
            daily_loss_percentage=30.0,
            margin_usage_percent=45.5,
            leverage=2.5,
            leverage_max=5.0,
            liquidation_buffer=15000.00,
            liquidation_price=25000.00,
            risk_level="MEDIUM",
            alerts=[
                {
                    "severity": "INFO",
                    "message": "Daily loss at 30% of limit"
                }
            ]
        )
        
        return metrics
    
    except Exception as e:
        logger.error(f"Error getting risk metrics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get risk metrics")


@router.get("/daily-loss", response_model=dict)
async def get_daily_loss(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get daily loss tracking information.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Daily loss metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from risk service
        return {
            "daily_loss_used": 1500.00,
            "daily_loss_limit": 5000.00,
            "daily_loss_percentage": 30.0,
            "last_loss_trade_time": "2024-01-15T14:32:00Z",
            "trades_today": 12,
            "losses_today": 3,
            "largest_loss": -800.00,
            "remaining_loss_capacity": 3500.00,
            "trades_until_limit": 4
        }
    
    except Exception as e:
        logger.error(f"Error getting daily loss: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get daily loss")


@router.get("/margin", response_model=dict)
async def get_margin_metrics(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get margin and leverage metrics.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Margin metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from wallet and risk services
        return {
            "total_equity": 100000.00,
            "used_margin": 45500.00,
            "available_margin": 54500.00,
            "margin_usage_percent": 45.5,
            "current_leverage": 2.5,
            "max_leverage": 5.0,
            "margin_call_level": 80.0,
            "liquidation_level": 100.0,
            "margin_call_percent": 56.25,
            "liquidation_percent": 111.25,
            "status": "NORMAL"
        }
    
    except Exception as e:
        logger.error(f"Error getting margin metrics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get margin metrics")


@router.get("/liquidation", response_model=dict)
async def get_liquidation_info(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get liquidation risk information.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Liquidation metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from wallet and risk services
        return {
            "liquidation_price": 25000.00,
            "liquidation_buffer": 15000.00,
            "buffer_percentage": 37.5,
            "status": "SAFE",
            "closest_position_symbol": "BTC/USD",
            "closest_liquidation_price": 28000.00,
            "distance_to_liquidation": 3000.00
        }
    
    except Exception as e:
        logger.error(f"Error getting liquidation info: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get liquidation info")


@router.get("/exposure", response_model=dict)
async def get_exposure_metrics(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get market exposure and concentration metrics.
    
    Args:
        authorization: Bearer token
        db: Database session
    
    Returns:
        Exposure metrics
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from execution and strategy services
        return {
            "total_long_exposure": 25000.00,
            "total_short_exposure": 12500.00,
            "net_exposure": 12500.00,
            "gross_exposure": 37500.00,
            "btc_concentration": 55.0,
            "eth_concentration": 30.0,
            "other_concentration": 15.0,
            "single_position_max": 60.0,
            "sector_concentration": {
                "crypto": 100.0
            },
            "strategy_concentration": {
                "strategy_001": 40.0,
                "strategy_002": 35.0,
                "strategy_003": 25.0
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting exposure metrics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get exposure metrics")


@router.get("/alerts", response_model=dict)
async def get_risk_alerts(
    severity: str = "ALL",  # INFO, WARNING, CRITICAL, ALL
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Get active risk alerts.
    
    Args:
        severity: Filter alerts by severity
        authorization: Bearer token
        db: Database session
    
    Returns:
        List of active alerts
    """
    user_id = get_current_user(authorization)
    if not user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    try:
        # TODO: Query from risk service
        alerts = [
            {
                "id": "alert_001",
                "severity": "INFO",
                "category": "DAILY_LOSS",
                "message": "Daily loss at 30% of limit (1,500 / 5,000)",
                "timestamp": "2024-01-15T14:32:00Z"
            },
            {
                "id": "alert_002",
                "severity": "WARNING",
                "category": "LEVERAGE",
                "message": "Leverage at 50% of maximum (2.5 / 5.0)",
                "timestamp": "2024-01-15T13:00:00Z"
            }
        ]
        
        if severity != "ALL":
            alerts = [a for a in alerts if a["severity"] == severity]
        
        return {
            "alerts": alerts,
            "total_alerts": len(alerts),
            "critical_count": sum(1 for a in alerts if a["severity"] == "CRITICAL"),
            "warning_count": sum(1 for a in alerts if a["severity"] == "WARNING"),
            "info_count": sum(1 for a in alerts if a["severity"] == "INFO")
        }
    
    except Exception as e:
        logger.error(f"Error getting risk alerts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get risk alerts")
