"""User API Key Model."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from .user import Base


class APIKey(Base):
    """API Key model for external integrations."""
    __tablename__ = "api_keys"

    # Use String(36) for UUID storage (SQLite compatible)
    key_id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), ForeignKey("users.user_id"), nullable=False, index=True)
    
    # Key storage (never store plaintext)
    key_hash = Column(String(255), nullable=False, index=True)  # SHA256 hash
    key_salt = Column(String(255), nullable=False)  # PBKDF2 salt
    
    # Metadata
    name = Column(String(255), nullable=False)  # User-friendly name
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)  # Optional expiration
    
    # Status
    is_revoked = Column(Boolean, default=False, nullable=False, index=True)
    revoked_at = Column(DateTime, nullable=True)
    
    # Audit
    ip_created = Column(String(45), nullable=True)  # IPv4/IPv6
    ip_last_used = Column(String(45), nullable=True)

    def __repr__(self):
        return f"<APIKey(key_id={self.key_id}, user_id={self.user_id}, name={self.name})>"
