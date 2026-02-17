"""Audit event models."""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any


class AuditEventSchema(BaseModel):
    """Audit event schema for storage."""

    event_id: str
    event_type: str
    timestamp: datetime
    user_id: str
    subject: str
    action: str
    details: Dict[str, Any]
    result: str
    trace_id: Optional[str] = None

    class Config:
        """Pydantic config."""
        json_schema_extra = {
            "example": {
                "event_id": "550e8400-e29b-41d4-a716-446655440000",
                "event_type": "order_placed",
                "timestamp": "2026-01-15T12:00:00Z",
                "user_id": "user123",
                "subject": "order456",
                "action": "Order placed",
                "details": {
                    "symbol": "BTCUSDT",
                    "side": "BUY",
                    "quantity": 0.1,
                    "price": 50000,
                },
                "result": "success",
                "trace_id": "trace789",
            }
        }


class AuditQueryFilter(BaseModel):
    """Filter for audit queries."""

    user_id: Optional[str] = None
    event_type: Optional[str] = None
    subject: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    limit: int = Field(default=100, le=1000)
    offset: int = Field(default=0, ge=0)
