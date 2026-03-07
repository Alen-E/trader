"""Risk Service Routes."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models import RiskLimit, RiskViolation, PortfolioRiskMetrics, ExposureLimit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("/limits/{user_id}")
async def get_risk_limits(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get risk limits for a user."""
    limits = db.query(RiskLimit).filter(RiskLimit.user_id == user_id).first()
    
    if not limits:
        raise HTTPException(status_code=404, detail="Risk limits not found")
    
    return {
        "user_id": user_id,
        "portfolio_limits": {
            "max_portfolio_value": limits.max_portfolio_value,
            "max_leverage": limits.max_leverage,
            "max_position_size_pct": limits.max_position_size_pct
        },
        "drawdown_limits": {
            "max_drawdown_pct": limits.max_drawdown_pct,
            "max_daily_loss_pct": limits.max_daily_loss_pct,
            "max_monthly_loss_pct": limits.max_monthly_loss_pct
        },
        "concentration_limits": {
            "max_sector_exposure_pct": limits.max_sector_exposure_pct,
            "max_single_position_pct": limits.max_single_position_pct
        }
    }


@router.post("/limits/{user_id}")
async def set_risk_limits(
    user_id: str,
    max_leverage: float = 2.0,
    max_drawdown_pct: float = 0.2,
    max_daily_loss_pct: float = 0.05,
    max_position_size_pct: float = 0.1,
    db: Session = Depends(get_db)
):
    """Set risk limits for a user."""
    try:
        limits = db.query(RiskLimit).filter(RiskLimit.user_id == user_id).first()
        
        if limits:
            limits.max_leverage = max_leverage
            limits.max_drawdown_pct = max_drawdown_pct
            limits.max_daily_loss_pct = max_daily_loss_pct
            limits.max_position_size_pct = max_position_size_pct
            limits.updated_at = datetime.utcnow()
        else:
            limits = RiskLimit(
                user_id=user_id,
                max_leverage=max_leverage,
                max_drawdown_pct=max_drawdown_pct,
                max_daily_loss_pct=max_daily_loss_pct,
                max_position_size_pct=max_position_size_pct
            )
            db.add(limits)
        
        db.commit()
        
        return {"message": "Risk limits updated", "user_id": user_id}
    except Exception as e:
        db.rollback()
        logger.error(f"Error setting risk limits: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics/{user_id}")
async def get_portfolio_risk_metrics(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get current portfolio risk metrics."""
    metrics = db.query(PortfolioRiskMetrics).filter(
        PortfolioRiskMetrics.user_id == user_id
    ).order_by(PortfolioRiskMetrics.timestamp.desc()).first()
    
    if not metrics:
        raise HTTPException(status_code=404, detail="Risk metrics not found")
    
    return {
        "user_id": user_id,
        "timestamp": metrics.timestamp,
        "portfolio": {
            "total_value": metrics.total_value,
            "cash": metrics.cash,
            "invested": metrics.invested,
            "leverage_ratio": metrics.leverage_ratio
        },
        "value_at_risk": {
            "var_95": metrics.var_95,
            "var_99": metrics.var_99,
            "cvar_95": metrics.cvar_95
        },
        "drawdown": {
            "current": metrics.current_drawdown_pct,
            "max": metrics.max_drawdown_pct,
            "recovery_days": metrics.days_to_recovery
        },
        "volatility": {
            "daily": metrics.daily_volatility,
            "annual": metrics.annual_volatility
        },
        "concentration": {
            "num_positions": metrics.num_positions,
            "concentration_ratio": metrics.concentration_ratio,
            "sector_exposure": metrics.sector_exposure
        }
    }


@router.post("/metrics/{user_id}")
async def record_portfolio_metrics(
    user_id: str,
    total_value: float,
    cash: float,
    invested: float,
    current_drawdown_pct: float,
    max_drawdown_pct: float,
    daily_volatility: float = None,
    num_positions: int = 0,
    db: Session = Depends(get_db)
):
    """Record portfolio risk metrics."""
    try:
        metrics = PortfolioRiskMetrics(
            user_id=user_id,
            total_value=total_value,
            cash=cash,
            invested=invested,
            leverage_ratio=total_value / cash if cash > 0 else 1.0,
            current_drawdown_pct=current_drawdown_pct,
            max_drawdown_pct=max_drawdown_pct,
            daily_volatility=daily_volatility,
            num_positions=num_positions
        )
        db.add(metrics)
        db.commit()
        
        return {"message": "Risk metrics recorded"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/violations/{user_id}")
async def get_risk_violations(
    user_id: str,
    unresolved_only: bool = True,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get risk violations for a user."""
    query = db.query(RiskViolation).filter(RiskViolation.user_id == user_id)
    
    if unresolved_only:
        query = query.filter(RiskViolation.is_resolved == False)
    
    violations = query.order_by(RiskViolation.detected_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "count": len(violations),
        "violations": [
            {
                "id": v.id,
                "type": v.violation_type,
                "severity": v.severity,
                "limit_value": v.limit_value,
                "current_value": v.current_value,
                "action_taken": v.action_taken,
                "detected_at": v.detected_at,
                "resolved": v.is_resolved
            }
            for v in violations
        ]
    }


@router.post("/violations/{user_id}")
async def record_violation(
    user_id: str,
    violation_type: str,
    limit_value: float,
    current_value: float,
    severity: str = "medium",
    action_taken: str = None,
    db: Session = Depends(get_db)
):
    """Record a risk violation."""
    try:
        violation = RiskViolation(
            user_id=user_id,
            violation_type=violation_type,
            limit_value=limit_value,
            current_value=current_value,
            severity=severity,
            action_taken=action_taken
        )
        db.add(violation)
        db.commit()
        
        logger.warning(
            f"Risk violation recorded: user={user_id}, type={violation_type}, "
            f"severity={severity}, action={action_taken}"
        )
        
        return {
            "message": "Violation recorded",
            "severity": severity,
            "action_taken": action_taken
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording violation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/violations/{violation_id}/resolve")
async def resolve_violation(
    violation_id: int,
    db: Session = Depends(get_db)
):
    """Mark violation as resolved."""
    violation = db.query(RiskViolation).filter(RiskViolation.id == violation_id).first()
    
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")
    
    try:
        violation.is_resolved = True
        violation.resolved_at = datetime.utcnow()
        db.commit()
        
        return {"message": "Violation resolved"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error resolving violation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/exposure/{user_id}")
async def get_exposure_limits(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get exposure limits by category."""
    limits = db.query(ExposureLimit).filter(ExposureLimit.user_id == user_id).all()
    
    return {
        "user_id": user_id,
        "count": len(limits),
        "exposures": [
            {
                "type": l.exposure_type,
                "key": l.exposure_key,
                "max_exposure_pct": l.max_exposure_pct,
                "current_exposure_pct": l.current_exposure_pct
            }
            for l in limits
        ]
    }


@router.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "risk_service"
    }
