"""Health Service Routes."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import get_db
from app.models import ServiceHealthCheck, SystemMetrics, AlertHistory, DependencyHealth

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


@router.get("/services")
async def get_services_health(
    db: Session = Depends(get_db)
):
    """Get health status of all services."""
    services = db.query(ServiceHealthCheck.service_name).distinct().all()
    
    health_status = {}
    for (service_name,) in services:
        latest = db.query(ServiceHealthCheck).filter(
            ServiceHealthCheck.service_name == service_name
        ).order_by(ServiceHealthCheck.timestamp.desc()).first()
        
        if latest:
            health_status[service_name] = {
                "is_healthy": latest.is_healthy,
                "status_code": latest.status_code,
                "response_time_ms": latest.response_time_ms,
                "last_check": latest.timestamp,
                "error_message": latest.error_message
            }
    
    overall_health = all(s['is_healthy'] for s in health_status.values())
    
    return {
        "overall_status": "healthy" if overall_health else "unhealthy",
        "services": health_status
    }


@router.get("/services/{service_name}")
async def get_service_health(
    service_name: str,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get health history for a service."""
    since = datetime.utcnow() - timedelta(hours=hours)
    
    checks = db.query(ServiceHealthCheck).filter(
        ServiceHealthCheck.service_name == service_name,
        ServiceHealthCheck.timestamp >= since
    ).order_by(ServiceHealthCheck.timestamp.desc()).all()
    
    if not checks:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Calculate uptime percentage
    healthy_count = sum(1 for c in checks if c.is_healthy)
    uptime_pct = (healthy_count / len(checks) * 100) if checks else 0
    
    return {
        "service_name": service_name,
        "uptime_pct": uptime_pct,
        "total_checks": len(checks),
        "healthy_checks": healthy_count,
        "recent_checks": [
            {
                "timestamp": c.timestamp,
                "is_healthy": c.is_healthy,
                "status_code": c.status_code,
                "response_time_ms": c.response_time_ms,
                "error": c.error_message
            }
            for c in checks[:10]
        ]
    }


@router.post("/services/{service_name}/check")
async def record_health_check(
    service_name: str,
    is_healthy: bool,
    status_code: int = None,
    response_time_ms: float = None,
    checks: dict = None,
    error_message: str = None,
    db: Session = Depends(get_db)
):
    """Record a health check result."""
    try:
        check = ServiceHealthCheck(
            service_name=service_name,
            is_healthy=is_healthy,
            status_code=status_code,
            response_time_ms=response_time_ms,
            checks=checks or {},
            error_message=error_message
        )
        db.add(check)
        db.commit()
        
        return {"message": "Health check recorded"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording health check: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system")
async def get_system_metrics(
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get system metrics."""
    since = datetime.utcnow() - timedelta(hours=hours)
    
    metrics = db.query(SystemMetrics).filter(
        SystemMetrics.timestamp >= since
    ).order_by(SystemMetrics.timestamp.desc()).all()
    
    if not metrics:
        return {"message": "No metrics available"}
    
    latest = metrics[0]
    
    return {
        "timestamp": latest.timestamp,
        "cpu": {
            "percent": latest.cpu_percent,
            "count": latest.cpu_count
        },
        "memory": {
            "percent": latest.memory_percent,
            "available_mb": latest.memory_available_mb,
            "used_mb": latest.memory_used_mb
        },
        "disk": {
            "percent": latest.disk_percent,
            "free_gb": latest.disk_free_gb,
            "used_gb": latest.disk_used_gb
        },
        "network": {
            "latency_ms": latest.network_latency_ms,
            "packet_loss_pct": latest.network_packet_loss_pct
        },
        "application": {
            "active_connections": latest.active_connections,
            "pending_requests": latest.pending_requests
        }
    }


@router.post("/system/metrics")
async def record_system_metrics(
    cpu_percent: float = None,
    memory_percent: float = None,
    disk_percent: float = None,
    active_connections: int = None,
    db: Session = Depends(get_db)
):
    """Record system metrics."""
    try:
        metrics = SystemMetrics(
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            disk_percent=disk_percent,
            active_connections=active_connections
        )
        db.add(metrics)
        db.commit()
        
        return {"message": "System metrics recorded"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts")
async def get_alerts(
    hours: int = 24,
    severity: str = None,
    db: Session = Depends(get_db)
):
    """Get recent alerts."""
    since = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(AlertHistory).filter(
        AlertHistory.detected_at >= since
    )
    
    if severity:
        query = query.filter(AlertHistory.severity == severity)
    
    alerts = query.order_by(AlertHistory.detected_at.desc()).all()
    
    return {
        "count": len(alerts),
        "alerts": [
            {
                "id": a.id,
                "type": a.alert_type,
                "severity": a.severity,
                "message": a.message,
                "detected_at": a.detected_at,
                "resolved_at": a.resolved_at,
                "auto_remediated": a.auto_remediated
            }
            for a in alerts
        ]
    }


@router.get("/dependencies")
async def get_dependencies_health(
    db: Session = Depends(get_db)
):
    """Get health of external dependencies."""
    dependencies = db.query(DependencyHealth).all()
    
    return {
        "count": len(dependencies),
        "dependencies": [
            {
                "name": d.dependency_name,
                "type": d.dependency_type,
                "is_available": d.is_available,
                "uptime_pct": d.uptime_pct,
                "avg_response_time_ms": d.avg_response_time_ms,
                "last_check": d.last_check
            }
            for d in dependencies
        ]
    }


@router.get("")
async def root_health():
    """Root health check."""
    return {
        "status": "healthy",
        "service": "health_service",
        "version": "1.0.0"
    }
