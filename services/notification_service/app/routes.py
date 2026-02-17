"""Notification Service Routes."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import get_db
from .service import NotificationService
from .schemas import NotificationCreate, NotificationResponse, NotificationSendRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.post("/create", response_model=NotificationResponse)
async def create_notification(
    request: NotificationCreate,
    db: Session = Depends(get_db)
):
    """Create a notification."""
    try:
        service = NotificationService(db)
        notification = service.create_notification(
            user_id=request.user_id,
            trigger_type=request.trigger_type,
            channel=request.channel,
            recipient=request.recipient,
            subject=request.subject,
            body=request.body,
            idempotency_key=request.idempotency_key
        )
        return notification
    except Exception as e:
        logger.error(f"Error creating notification: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/send", response_model=NotificationResponse)
async def send_notification(
    request: NotificationSendRequest,
    db: Session = Depends(get_db)
):
    """Send a notification."""
    try:
        service = NotificationService(db)
        notification = await service.send_notification(request.notification_id)
        return notification
    except Exception as e:
        logger.error(f"Error sending notification: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(
    notification_id: str,
    db: Session = Depends(get_db)
):
    """Get a notification by ID."""
    service = NotificationService(db)
    notification = service.get_notification(notification_id)
    
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return notification


@router.get("/user/{user_id}")
async def list_user_notifications(
    user_id: str,
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """List notifications for a user."""
    service = NotificationService(db)
    notifications = service.list_notifications(user_id, skip, limit)
    return {"notifications": notifications, "count": len(notifications)}


@router.get("/admin/failed")
async def list_failed_notifications(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """List failed notifications (admin)."""
    service = NotificationService(db)
    notifications = service.list_failed_notifications(skip, limit)
    return {"notifications": notifications, "count": len(notifications)}
