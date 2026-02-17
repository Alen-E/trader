"""Global kill switch for emergency trading halt."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from observability.logging import get_logger


logger = get_logger(__name__)


class KillSwitchReason(str, Enum):
    """Reasons for kill switch activation."""

    MANUAL = "manual"
    EXCHANGE_ERROR = "exchange_error"
    API_ERROR = "api_error"
    RISK_BREACH = "risk_breach"
    DRAWDOWN_BREACH = "drawdown_breach"
    SYSTEMIC_RISK = "systemic_risk"
    UNKNOWN = "unknown"


@dataclass
class KillSwitch:
    """Global kill switch."""

    is_active: bool = False
    reason: Optional[KillSwitchReason] = None
    triggered_by: Optional[str] = None
    triggered_at: Optional[datetime] = None
    force_close_positions: bool = False
    metadata: dict = field(default_factory=dict)

    def activate(
        self,
        reason: KillSwitchReason,
        triggered_by: str,
        force_close: bool = False,
        metadata: dict = None,
    ) -> None:
        """Activate kill switch.

        Args:
            reason: Reason for activation.
            triggered_by: User or system that triggered.
            force_close: Whether to force close all positions.
            metadata: Additional metadata.
        """
        self.is_active = True
        self.reason = reason
        self.triggered_by = triggered_by
        self.triggered_at = datetime.utcnow()
        self.force_close_positions = force_close
        self.metadata = metadata or {}

        logger.critical(
            "Kill switch activated",
            context={
                "reason": reason.value,
                "triggered_by": triggered_by,
                "force_close": force_close,
            },
        )

    def deactivate(self, deactivated_by: str) -> None:
        """Deactivate kill switch.

        Args:
            deactivated_by: User that deactivated.
        """
        self.is_active = False
        logger.info(
            "Kill switch deactivated",
            context={"deactivated_by": deactivated_by},
        )

    def is_triggered(self) -> bool:
        """Check if kill switch is active.

        Returns:
            True if active.
        """
        return self.is_active


class KillSwitchManager:
    """Manager for global kill switch."""

    def __init__(self):
        """Initialize kill switch manager."""
        self.kill_switch = KillSwitch()
        self.history = []

    def activate(
        self,
        reason: KillSwitchReason,
        triggered_by: str,
        force_close: bool = False,
        metadata: dict = None,
    ) -> None:
        """Activate kill switch.

        Args:
            reason: Reason for activation.
            triggered_by: User or system that triggered.
            force_close: Whether to force close positions.
            metadata: Additional metadata.
        """
        self.kill_switch.activate(reason, triggered_by, force_close, metadata)
        self.history.append({
            "action": "activate",
            "timestamp": datetime.utcnow(),
            "reason": reason.value,
            "triggered_by": triggered_by,
        })

    def deactivate(self, deactivated_by: str) -> None:
        """Deactivate kill switch.

        Args:
            deactivated_by: User that deactivated.
        """
        self.kill_switch.deactivate(deactivated_by)
        self.history.append({
            "action": "deactivate",
            "timestamp": datetime.utcnow(),
            "deactivated_by": deactivated_by,
        })

    def is_active(self) -> bool:
        """Check if kill switch is active.

        Returns:
            True if active.
        """
        return self.kill_switch.is_triggered()

    def should_force_close(self) -> bool:
        """Check if positions should be force closed.

        Returns:
            True if positions should be closed.
        """
        return self.kill_switch.is_triggered() and self.kill_switch.force_close_positions

    def get_status(self) -> dict:
        """Get kill switch status.

        Returns:
            Status dictionary.
        """
        return {
            "is_active": self.kill_switch.is_active,
            "reason": self.kill_switch.reason.value if self.kill_switch.reason else None,
            "triggered_by": self.kill_switch.triggered_by,
            "triggered_at": self.kill_switch.triggered_at,
            "force_close_positions": self.kill_switch.force_close_positions,
        }

    def get_history(self) -> list:
        """Get activation history.

        Returns:
            List of activation/deactivation events.
        """
        return self.history
