"""Audit Log Schemas."""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class AuditLogRequest(BaseModel):
    """Request to create audit log."""
    user_id: str = Field(..., description="User ID")
    event_type: str = Field(..., description="Event type")
    description: Optional[str] = Field(None, description="Event description")
    amount: Optional[float] = Field(None, description="Amount involved")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class AuditLogResponse(BaseModel):
    """Audit log response."""
    id: str
    user_id: str
    event_type: str
    event_timestamp: datetime
    sequence_number: str
    description: Optional[str]
    amount: Optional[float]
    metadata_json: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ComplianceReportResponse(BaseModel):
    """Compliance report."""
    report_date: datetime
    total_events: int
    events_by_type: Dict[str, int]
    users_with_activity: int
    proof_of_reserves: Dict[str, float]
