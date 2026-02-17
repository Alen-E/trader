"""Idempotency invariant validator."""

from typing import Optional

from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class IdempotencyValidator:
    """Validate that duplicate events don't cause duplicates.

    Invariant: Duplicate fill events must not double-count positions/balance.
    """

    def __init__(self):
        """Initialize validator."""
        self.duplicate_events_detected: int = 0
        self.duplicates_handled_safely: int = 0

    def record_duplicate_event(self, event_id: str) -> None:
        """Record duplicate event detection.

        Args:
            event_id: Event identifier
        """
        self.duplicate_events_detected += 1
        logger.warning("Duplicate event detected", event_id=event_id)

    def record_safe_duplicate_handling(self) -> None:
        """Record safe handling of duplicate."""
        self.duplicates_handled_safely += 1

    def validate(self) -> bool:
        """Check idempotency invariants.

        Returns:
            True if duplicates were handled safely, False if any were missed
        """
        if self.duplicate_events_detected > 0:
            if self.duplicates_handled_safely < self.duplicate_events_detected:
                logger.critical(
                    "INVARIANT VIOLATION: Unhandled duplicate events",
                    detected=self.duplicate_events_detected,
                    handled=self.duplicates_handled_safely,
                )
                return False

            logger.info(
                "All duplicates handled safely",
                total=self.duplicate_events_detected,
            )

        return True

    def reset(self) -> None:
        """Reset counters."""
        self.duplicate_events_detected = 0
        self.duplicates_handled_safely = 0
