"""Alert management system."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Callable
from uuid import uuid4

from observability.logging import get_logger


logger = get_logger(__name__)


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Alert notification."""

    alert_id: str = field(default_factory=lambda: str(uuid4()))
    severity: AlertSeverity = AlertSeverity.INFO
    title: str = ""
    message: str = ""
    component: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict = field(default_factory=dict)
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary.

        Returns:
            Dictionary representation.
        """
        return {
            "alert_id": self.alert_id,
            "severity": self.severity.value,
            "title": self.title,
            "message": self.message,
            "component": self.component,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
            "is_resolved": self.is_resolved,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class AlertManager:
    """Manages and dispatches alerts."""

    def __init__(self):
        """Initialize alert manager."""
        self.alerts: Dict[str, Alert] = {}
        self.handlers: Dict[AlertSeverity, List[Callable]] = {
            severity: [] for severity in AlertSeverity
        }
        self.history: List[Alert] = []

    def subscribe(
        self,
        severity: AlertSeverity,
        handler: Callable[[Alert], None],
    ) -> None:
        """Subscribe to alerts of given severity.

        Args:
            severity: Minimum severity level.
            handler: Callback function.
        """
        self.handlers[severity].append(handler)

    def create_alert(
        self,
        severity: AlertSeverity,
        title: str,
        message: str,
        component: str = "unknown",
        metadata: Dict = None,
    ) -> Alert:
        """Create and dispatch alert.

        Args:
            severity: Alert severity.
            title: Alert title.
            message: Alert message.
            component: Component that triggered alert.
            metadata: Additional metadata.

        Returns:
            Created Alert.
        """
        alert = Alert(
            severity=severity,
            title=title,
            message=message,
            component=component,
            metadata=metadata or {},
        )

        self.alerts[alert.alert_id] = alert
        self.history.append(alert)

        # Log alert
        logger.warning(
            f"Alert: {severity.value} - {title}",
            context={
                "alert_id": alert.alert_id,
                "severity": severity.value,
                "message": message,
                "component": component,
            },
        )

        # Dispatch to handlers
        self._dispatch(alert)

        return alert

    def _dispatch(self, alert: Alert) -> None:
        """Dispatch alert to handlers.

        Args:
            alert: Alert to dispatch.
        """
        for severity in AlertSeverity:
            if alert.severity.value >= severity.value or severity == AlertSeverity.INFO:
                for handler in self.handlers.get(severity, []):
                    try:
                        handler(alert)
                    except Exception as e:
                        logger.error(
                            f"Error dispatching alert: {e}",
                            exception=e,
                        )

    def resolve_alert(self, alert_id: str) -> Optional[Alert]:
        """Mark alert as resolved.

        Args:
            alert_id: Alert ID.

        Returns:
            Resolved alert or None.
        """
        alert = self.alerts.get(alert_id)
        if alert:
            alert.is_resolved = True
            alert.resolved_at = datetime.utcnow()
            logger.info(
                f"Alert resolved: {alert_id}",
                context={"alert_id": alert_id},
            )
        return alert

    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts.

        Returns:
            List of unresolved alerts.
        """
        return [a for a in self.alerts.values() if not a.is_resolved]

    def get_alerts_by_severity(self, severity: AlertSeverity) -> List[Alert]:
        """Get alerts by severity.

        Args:
            severity: Alert severity.

        Returns:
            List of alerts.
        """
        return [a for a in self.history if a.severity == severity]

    def get_alerts_by_component(self, component: str) -> List[Alert]:
        """Get alerts by component.

        Args:
            component: Component name.

        Returns:
            List of alerts.
        """
        return [a for a in self.history if a.component == component]

    def get_status(self) -> dict:
        """Get alert manager status.

        Returns:
            Status dictionary.
        """
        active = self.get_active_alerts()
        return {
            "active_alerts": len(active),
            "total_alerts": len(self.history),
            "critical_count": len(
                [a for a in active if a.severity == AlertSeverity.CRITICAL]
            ),
            "error_count": len(
                [a for a in active if a.severity == AlertSeverity.ERROR]
            ),
            "active": [a.to_dict() for a in active],
        }
