"""User Advanced Schemas - API Keys, KYC, Audit Logs."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field


# ========================================================================
# API KEY SCHEMAS
# ========================================================================

class APIKeyCreateRequest(BaseModel):
    """Create API key request."""
    name: str = Field(..., min_length=1, max_length=255)
    expires_at: Optional[datetime] = None


class APIKeyResponse(BaseModel):
    """API key response (returned only on creation)."""
    key_id: str
    name: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    api_key: str  # Only returned on creation, never after


class APIKeyListItem(BaseModel):
    """API key list item (without secret)."""
    key_id: str
    name: str
    created_at: datetime
    last_used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class APIKeyListResponse(BaseModel):
    """List of API keys."""
    keys: List[APIKeyListItem]


# ========================================================================
# KYC SCHEMAS
# ========================================================================

class KYCSubmitRequest(BaseModel):
    """KYC submission request."""
    kyc_provider: str = Field(..., description="e.g., 'trubl', 'veriff', 'manual'")
    provider_reference: str = Field(..., description="Reference ID from KYC provider")


class KYCStatusResponse(BaseModel):
    """KYC status response."""
    kyc_status: str  # NOT_STARTED, IN_REVIEW, APPROVED, REJECTED
    kyc_provider_reference: Optional[str] = None
    kyc_submitted_at: Optional[datetime] = None
    kyc_approved_at: Optional[datetime] = None


# ========================================================================
# AUDIT LOG SCHEMAS
# ========================================================================

class AuditLogResponse(BaseModel):
    """Individual audit log entry."""
    log_id: str
    user_id: Optional[str] = None  # Not included in user's own logs
    action_type: str
    resource_type: Optional[str] = None
    result: str  # SUCCESS, FAILED, DENIED
    timestamp: datetime
    details: Dict[str, Any] = {}


class AuditLogListResponse(BaseModel):
    """List of audit logs."""
    logs: List[AuditLogResponse]
    total: int
