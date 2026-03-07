"""Backtest Service Routes."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models import BacktestJob, BacktestTrade, BacktestMetrics

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/backtest", tags=["backtest"])


@router.post("/jobs")
async def create_backtest_job(
    user_id: str,
    strategy_id: str,
    start_date: datetime,
    end_date: datetime,
    initial_capital: float,
    trading_pairs: list,
    db: Session = Depends(get_db)
):
    """Create a new backtest job."""
    logger.info(f"Creating backtest job for user {user_id}, strategy {strategy_id}")
    
    try:
        job = BacktestJob(
            id=f"bt_{user_id}_{strategy_id}_{int(datetime.utcnow().timestamp())}",
            user_id=user_id,
            strategy_id=strategy_id,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            trading_pairs=trading_pairs,
            job_status="PENDING"
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        
        return {
            "job_id": job.id,
            "status": "created",
            "job_status": job.job_status
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating backtest job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}")
async def get_backtest_job(
    job_id: str,
    db: Session = Depends(get_db)
):
    """Get backtest job details."""
    job = db.query(BacktestJob).filter(BacktestJob.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Backtest job not found")
    
    return {
        "id": job.id,
        "user_id": job.user_id,
        "strategy_id": job.strategy_id,
        "status": job.job_status,
        "progress_pct": job.progress_pct,
        "start_date": job.start_date,
        "end_date": job.end_date,
        "results": {
            "total_return": job.total_return,
            "sharpe_ratio": job.sharpe_ratio,
            "max_drawdown": job.max_drawdown,
            "win_rate": job.win_rate,
            "profit_factor": job.profit_factor
        } if job.job_status == "COMPLETED" else None
    }


@router.get("/jobs/{job_id}/trades")
async def get_backtest_trades(
    job_id: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get trades from backtest job."""
    trades = db.query(BacktestTrade).filter(
        BacktestTrade.job_id == job_id
    ).offset(skip).limit(limit).all()
    
    return {
        "count": len(trades),
        "trades": [
            {
                "id": t.id,
                "symbol": t.symbol,
                "side": t.side,
                "entry_price": t.entry_price,
                "exit_price": t.exit_price,
                "quantity": t.quantity,
                "pnl": t.pnl,
                "pnl_pct": t.pnl_pct,
                "entry_time": t.entry_time,
                "exit_time": t.exit_time
            }
            for t in trades
        ]
    }


@router.post("/jobs/{job_id}/run")
async def run_backtest(
    job_id: str,
    db: Session = Depends(get_db)
):
    """Start backtest job."""
    job = db.query(BacktestJob).filter(BacktestJob.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Backtest job not found")
    
    try:
        job.job_status = "RUNNING"
        job.started_at = datetime.utcnow()
        db.commit()
        
        # TODO: Queue actual backtest execution
        
        return {
            "job_id": job.id,
            "status": "started",
            "job_status": job.job_status
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error running backtest: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results/{job_id}")
async def get_backtest_results(
    job_id: str,
    db: Session = Depends(get_db)
):
    """Get detailed backtest results."""
    job = db.query(BacktestJob).filter(BacktestJob.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Backtest job not found")
    
    if job.job_status != "COMPLETED":
        raise HTTPException(
            status_code=400,
            detail=f"Backtest not completed yet. Status: {job.job_status}"
        )
    
    metrics = db.query(BacktestMetrics).filter(
        BacktestMetrics.job_id == job_id
    ).first()
    
    if not metrics:
        return {"message": "Results being processed"}
    
    return {
        "job_id": job.id,
        "period": {
            "start": job.start_date,
            "end": job.end_date
        },
        "returns": {
            "total": metrics.total_return,
            "annual": metrics.annual_return,
            "sharpe": metrics.sharpe_ratio,
            "sortino": metrics.sortino_ratio,
            "calmar": metrics.calmar_ratio
        },
        "risk": {
            "max_drawdown": metrics.max_drawdown,
            "var_95": metrics.var_95,
            "cvar_95": metrics.cvar_95
        },
        "trades": {
            "total": metrics.total_trades,
            "winning": metrics.winning_trades,
            "losing": metrics.losing_trades,
            "win_rate": metrics.win_rate,
            "profit_factor": metrics.profit_factor
        }
    }


@router.delete("/jobs/{job_id}")
async def delete_backtest_job(
    job_id: str,
    db: Session = Depends(get_db)
):
    """Delete a backtest job."""
    job = db.query(BacktestJob).filter(BacktestJob.id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Backtest job not found")
    
    try:
        db.delete(job)
        db.commit()
        
        return {"message": "Backtest job deleted"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting backtest job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def backtest_health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "backtest_service"
    }
