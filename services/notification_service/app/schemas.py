"""Notification Service Schemas."""

from typing import Optional
from pydantic import BaseModel, EmailStr


class NotificationCreate(BaseModel):
    """Create notification request."""
    user_id: str
    trigger_type: str
    channel: str
    recipient: str
    subject: Optional[str] = None
    body: str
    idempotency_key: Optional[str] = None


class NotificationResponse(BaseModel):
    """Notification response."""
    id: str
    user_id: str
    trigger_type: str
    channel: str
    recipient: str
    subject: Optional[str]
    body: str
    status: str
    retry_count: str
    idempotency_key: str
    created_at: Optional[str]
    sent_at: Optional[str]
    error_message: Optional[str]


class NotificationSendRequest(BaseModel):
    """Send notification request."""
    notification_id: str
