"""Notification Service Main Logic."""

import logging
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from .models import Notification, NotificationStatus, NotificationChannel, NotificationTrigger
from .channels import NotificationChannelFactory

logger = logging.getLogger(__name__)


class NotificationService:
    """Core notification service logic."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_notification(
        self,
        user_id: str,
        trigger_type: str,
        channel: str,
        recipient: str,
        subject: Optional[str],
        body: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Create a notification with idempotency."""
        
        # Generate idempotency key if not provided
        if not idempotency_key:
            idempotency_key = str(uuid.uuid4())
        
        # Check if notification already exists (idempotency)
        existing = self.db.query(Notification).filter(
            Notification.idempotency_key == idempotency_key
        ).first()
        
        if existing:
            logger.info(f"Notification already created with idempotency_key: {idempotency_key}")
            return existing.to_dict()
        
        # Create new notification
        notification = Notification(
            user_id=user_id,
            trigger_type=NotificationTrigger(trigger_type),
            channel=NotificationChannel(channel),
            recipient=recipient,
            subject=subject,
            body=body,
            idempotency_key=idempotency_key,
            status=NotificationStatus.PENDING
        )
        
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        
        logger.info(f"Notification created: {notification.id}")
        return notification.to_dict()
    
    async def send_notification(self, notification_id: str) -> dict:
        """Send a notification and handle retries."""
        
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id
        ).first()
        
        if not notification:
            raise ValueError(f"Notification not found: {notification_id}")
        
        if notification.status == NotificationStatus.SENT:
            logger.info(f"Notification already sent: {notification_id}")
            return notification.to_dict()
        
        try:
            # Get appropriate channel
            channel = NotificationChannelFactory.get_channel(notification.channel.value)
            
            if not channel:
                raise ValueError(f"Unknown channel: {notification.channel}")
            
            # Send based on channel type
            if notification.channel == NotificationChannel.EMAIL:
                await channel.send(
                    notification.recipient,
                    notification.subject or "Notification",
                    notification.body
                )
            elif notification.channel == NotificationChannel.WEBHOOK:
                payload = {
                    "user_id": notification.user_id,
                    "trigger_type": notification.trigger_type.value,
                    "message": notification.body
                }
                await channel.send(notification.recipient, payload)
            elif notification.channel == NotificationChannel.SMS:
                await channel.send(notification.recipient, notification.body)
            
            # Mark as sent
            notification.status = NotificationStatus.SENT
            notification.sent_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Notification sent: {notification_id}")
            return notification.to_dict()
        
        except Exception as e:
            # Update retry count
            retry_count = int(notification.retry_count or 0) + 1
            notification.retry_count = str(retry_count)
            
            if retry_count >= 3:
                notification.status = NotificationStatus.FAILED
                notification.error_message = str(e)
            else:
                notification.status = NotificationStatus.RETRYING
                notification.error_message = str(e)
            
            self.db.commit()
            logger.error(f"Failed to send notification {notification_id}: {str(e)}")
            raise
    
    def get_notification(self, notification_id: str) -> Optional[dict]:
        """Get notification by ID."""
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id
        ).first()
        
        return notification.to_dict() if notification else None
    
    def list_notifications(self, user_id: str, skip: int = 0, limit: int = 10) -> list:
        """List notifications for a user."""
        notifications = self.db.query(Notification).filter(
            Notification.user_id == user_id
        ).offset(skip).limit(limit).all()
        
        return [n.to_dict() for n in notifications]
    
    def list_failed_notifications(self, skip: int = 0, limit: int = 10) -> list:
        """List failed notifications for retry."""
        notifications = self.db.query(Notification).filter(
            Notification.status.in_([NotificationStatus.FAILED, NotificationStatus.RETRYING])
        ).offset(skip).limit(limit).all()
        
        return [n.to_dict() for n in notifications]
