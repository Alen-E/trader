"""User Audit Log Model."""

from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base

from .user import Base


class AuditActionType(str, Enum):
    """Audit action types."""
    # Authentication
    USER_REGISTERED = "USER_REGISTERED"
    USER_AUTHENTICATED = "USER_AUTHENTICATED"
    USER_AUTH_FAILED = "USER_AUTH_FAILED"
    
    # 2FA
    USER_2FA_ENABLED = "USER_2FA_ENABLED"
    USER_2FA_DISABLED = "USER_2FA_DISABLED"
    USER_2FA_VERIFIED = "USER_2FA_VERIFIED"
    USER_2FA_FAILED = "USER_2FA_FAILED"
    
    # API Keys
    API_KEY_CREATED = "API_KEY_CREATED"
    API_KEY_REVOKED = "API_KEY_REVOKED"
    API_KEY_USED = "API_KEY_USED"
    
    # KYC
    KYC_SUBMITTED = "KYC_SUBMITTED"
    KYC_VERIFIED = "KYC_VERIFIED"
    KYC_REJECTED = "KYC_REJECTED"
    
    # Admin actions
    USER_SUSPENDED = "USER_SUSPENDED"
    USER_REACTIVATED = "USER_REACTIVATED"
    USER_ROLE_CHANGED = "USER_ROLE_CHANGED"
    
    # Account
    PASSWORD_CHANGED = "PASSWORD_CHANGED"
    EMAIL_CHANGED = "EMAIL_CHANGED"
    

class AuditLog(Base):
    """Immutable audit log for all user activities."""
    __tablename__ = "audit_logs"

    # Use String(36) for UUID storage (SQLite compatible)
    log_id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), ForeignKey("users.user_id"), nullable=False, index=True)
    
    # Action details
    action_type = Column(String(50), nullable=False, index=True)
    resource_id = Column(String(255), nullable=True)  # What was modified
    resource_type = Column(String(50), nullable=True)  # e.g., "api_key", "password"
    
    # Context
    ip_address = Column(String(45), nullable=True)  # IPv4/IPv6
    user_agent = Column(Text, nullable=True)
    
    # Result
    result = Column(String(20), default="SUCCESS", nullable=False)  # SUCCESS, FAILED, DENIED
    result_message = Column(Text, nullable=True)  # Error or status message
    
    # Details (JSON for flexibility)
    details = Column(JSON, default={}, nullable=False)
    
    # Timestamp (immutable)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f"<AuditLog(log_id={self.log_id}, user_id={self.user_id}, action={self.action_type})>"
