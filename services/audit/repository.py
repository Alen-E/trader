"""Audit event repository (in-memory and PostgreSQL)."""

from typing import List, Optional
from datetime import datetime
from .audit_logger import AuditEvent, AuditEventType


class AuditRepository:
    """Repository for audit events."""

    def __init__(self):
        """Initialize audit repository."""
        self.events: List[AuditEvent] = []

    def save(self, event: AuditEvent) -> None:
        """Save audit event.

        Args:
            event: AuditEvent to save.
        """
        self.events.append(event)

    def find_by_id(self, event_id: str) -> Optional[AuditEvent]:
        """Find event by ID.

        Args:
            event_id: Event ID.

        Returns:
            AuditEvent or None.
        """
        for event in self.events:
            if event.event_id == event_id:
                return event
        return None

    def find_by_user(self, user_id: str) -> List[AuditEvent]:
        """Find events by user.

        Args:
            user_id: User ID.

        Returns:
            List of AuditEvent objects.
        """
        return [e for e in self.events if e.user_id == user_id]

    def find_by_type(self, event_type: AuditEventType) -> List[AuditEvent]:
        """Find events by type.

        Args:
            event_type: Event type.

        Returns:
            List of AuditEvent objects.
        """
        return [e for e in self.events if e.event_type == event_type]

    def find_by_subject(self, subject: str) -> List[AuditEvent]:
        """Find events by subject.

        Args:
            subject: Subject identifier.

        Returns:
            List of AuditEvent objects.
        """
        return [e for e in self.events if e.subject == subject]

    def find_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> List[AuditEvent]:
        """Find events in date range.

        Args:
            start_date: Start date.
            end_date: End date.

        Returns:
            List of AuditEvent objects.
        """
        return [
            e for e in self.events
            if start_date <= e.timestamp <= end_date
        ]

    def find_all(
        self,
        user_id: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        subject: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditEvent]:
        """Find all events with optional filters.

        Args:
            user_id: Filter by user.
            event_type: Filter by event type.
            subject: Filter by subject.
            limit: Result limit.
            offset: Result offset.

        Returns:
            List of AuditEvent objects.
        """
        results = self.events

        if user_id:
            results = [e for e in results if e.user_id == user_id]

        if event_type:
            results = [e for e in results if e.event_type == event_type]

        if subject:
            results = [e for e in results if e.subject == subject]

        # Sort by timestamp descending
        results = sorted(results, key=lambda e: e.timestamp, reverse=True)

        return results[offset : offset + limit]

    def count(self) -> int:
        """Count total events.

        Returns:
            Total number of events.
        """
        return len(self.events)

    def verify_integrity(self) -> bool:
        """Verify audit log integrity.

        Returns:
            True if integrity is valid.
        """
        # Check for duplicates
        event_ids = [e.event_id for e in self.events]
        if len(event_ids) != len(set(event_ids)):
            return False

        # Verify timestamps are in order
        for i in range(1, len(self.events)):
            if self.events[i].timestamp < self.events[i - 1].timestamp:
                return False

        return True

    def export_as_json(self) -> list:
        """Export all events as JSON.

        Returns:
            List of event dictionaries.
        """
        return [e.to_dict() for e in self.events]
