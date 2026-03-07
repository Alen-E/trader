"""Audit Routes."""

import logging
import json
import sys
from datetime import datetime
from uuid import uuid4
from pathlib import Path
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import AuditLog, AuditEventType
from app.schemas import (
    AuditLogRequest,
    AuditLogResponse,
    ComplianceReportResponse,
)

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.append(notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logger = logging.getLogger(__name__)
    logger.warning("Notification service not available")
    notification_client = None

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/audit", tags=["audit"])

# Global sequence counter for deterministic ordering
_sequence_counter = 0


def _get_next_sequence() -> str:
    """Get next sequence number."""
    global _sequence_counter
    _sequence_counter += 1
    timestamp = datetime.utcnow().isoformat()
    return f"{timestamp}#{_sequence_counter}"


@router.post("/log", response_model=AuditLogResponse)
async def create_audit_log(
    request: AuditLogRequest,
    db: Session = Depends(get_db)
) -> AuditLogResponse:
    """Create immutable audit log entry."""
    logger.info(f"Creating audit log for {request.user_id}: {request.event_type}")
    
    metadata_str = None
    if request.metadata:
        metadata_str = json.dumps(request.metadata)
    
    audit_log = AuditLog(
        user_id=request.user_id,
        event_type=request.event_type,
        event_timestamp=datetime.utcnow(),
        sequence_number=_get_next_sequence(),
        description=request.description,
        amount=request.amount,
        metadata_json=metadata_str,
    )
    
    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)
    
    # Send security alert for critical audit events
    if notification_client and request.event_type in ["unauthorized_access", "failed_login", "data_export", "permission_change"]:
        try:
            notification_client.send_security_alert(
                user_id=request.user_id,
                email=f"user_{request.user_id}@platform.local",
                alert_type="audit_event",
                description=f"Critical audit event: {request.event_type}. {request.description}"
            )
        except Exception as e:
            logger.warning(f"Failed to send audit notification: {e}")
    
    logger.info(f"Audit log created: {audit_log.id}")
    return AuditLogResponse.from_orm(audit_log)


@router.get("/logs/{user_id}", response_model=list)
async def get_user_audit_logs(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get all audit logs for a user."""
    logs = db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).order_by(AuditLog.created_at).all()
    
    return [AuditLogResponse.from_orm(log) for log in logs]


@router.get("/logs/event/{event_type}", response_model=list)
async def get_logs_by_event_type(
    event_type: str,
    db: Session = Depends(get_db)
):
    """Get logs by event type."""
    logs = db.query(AuditLog).filter(
        AuditLog.event_type == event_type
    ).order_by(AuditLog.created_at).all()
    
    return [AuditLogResponse.from_orm(log) for log in logs]


@router.get("/report/compliance")
async def get_compliance_report(db: Session = Depends(get_db)):
    """Get daily compliance report."""
    logger.info("Generating compliance report")
    
    # Count total events
    total_events = db.query(func.count(AuditLog.id)).scalar()
    
    # Count events by type
    events_by_type = defaultdict(int)
    type_counts = db.query(
        AuditLog.event_type,
        func.count(AuditLog.id)
    ).group_by(AuditLog.event_type).all()
    
    for event_type, count in type_counts:
        events_by_type[event_type] = count
    
    # Count unique users
    users_with_activity = db.query(
        func.count(func.distinct(AuditLog.user_id))
    ).scalar()
    
    return {
        "report_date": datetime.utcnow(),
        "total_events": total_events or 0,
        "events_by_type": dict(events_by_type),
        "users_with_activity": users_with_activity or 0,
        "proof_of_reserves": {
            "status": "pending",
            "note": "Implement based on wallet balances"
        }
    }


@router.get("/report/user/{user_id}")
async def get_user_compliance_report(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Get compliance report for user."""
    logs = db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).order_by(AuditLog.created_at).all()
    
    # Calculate totals
    total_deposits = sum(log.amount or 0 for log in logs 
                        if log.event_type == AuditEventType.WALLET_DEPOSIT.value)
    total_withdrawals = sum(log.amount or 0 for log in logs 
                           if log.event_type == AuditEventType.WALLET_WITHDRAWAL.value)
    total_fees = sum(log.amount or 0 for log in logs 
                    if log.event_type == AuditEventType.FEE_DEDUCTED.value)
    
    return {
        "user_id": user_id,
        "total_events": len(logs),
        "total_deposits": total_deposits,
        "total_withdrawals": total_withdrawals,
        "total_fees": total_fees,
        "net_flow": total_deposits - total_withdrawals - total_fees,
        "events": [AuditLogResponse.from_orm(log) for log in logs]
    }


@router.get("/export/csv/{user_id}")
async def export_user_logs_csv(
    user_id: str,
    db: Session = Depends(get_db)
):
    """Export user audit logs as CSV."""
    logs = db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).order_by(AuditLog.created_at).all()
    
    # Build CSV content
    csv_content = "ID,User,EventType,Timestamp,Description,Amount\n"
    for log in logs:
        csv_content += (
            f"{log.id},{log.user_id},{log.event_type},"
            f"{log.event_timestamp},{log.description or ''},"
            f"{log.amount or ''}\n"
        )
    
    return {
        "filename": f"audit_logs_{user_id}.csv",
        "content": csv_content,
        "format": "csv"
    }


@router.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "audit_service"
    }
