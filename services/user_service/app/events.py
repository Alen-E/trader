"""User Service Events."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID


class UserEventType(str, Enum):
    """User event types."""
    USER_CREATED = "user_created"
    USER_AUTHENTICATED = "user_authenticated"
    USER_2FA_ENABLED = "user_2fa_enabled"
    USER_KYC_APPROVED = "user_kyc_approved"
    USER_KYC_REJECTED = "user_kyc_rejected"
    USER_SUSPENDED = "user_suspended"


@dataclass
class DeterministicEvent:
    """Base event for deterministic execution."""
    event_id: str
    event_type: str
    sequence: int
    event_time: datetime
    source_service: str = "user_service"
    payload: dict = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "sequence": self.sequence,
            "event_time": self.event_time.isoformat(),
            "source_service": self.source_service,
            "payload": self.payload or {},
        }


@dataclass
class UserCreatedEvent(DeterministicEvent):
    """User created event."""
    user_id: str = None
    email: str = None
    role: str = "USER"

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "user_id": self.user_id,
            "email": self.email,
            "role": self.role,
        })


@dataclass
class UserAuthenticatedEvent(DeterministicEvent):
    """User authenticated event."""
    user_id: str = None
    email: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "user_id": self.user_id,
            "email": self.email,
        })


@dataclass
class UserKYCApprovedEvent(DeterministicEvent):
    """User KYC approved event."""
    user_id: str = None
    kyc_provider_reference: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "user_id": self.user_id,
            "kyc_provider_reference": self.kyc_provider_reference,
        })


@dataclass
class UserSuspendedEvent(DeterministicEvent):
    """User suspended event."""
    user_id: str = None
    reason: str = None

    def __post_init__(self):
        if self.payload is None:
            self.payload = {}
        self.payload.update({
            "user_id": self.user_id,
            "reason": self.reason,
        })
