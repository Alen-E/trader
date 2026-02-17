"""Alert delivery channels."""

from abc import ABC, abstractmethod
from typing import Optional
import json

from .alert_manager import Alert
from observability.logging import get_logger


logger = get_logger(__name__)


class AlertChannel(ABC):
    """Abstract alert channel."""

    @abstractmethod
    def send(self, alert: Alert) -> bool:
        """Send alert.

        Args:
            alert: Alert to send.

        Returns:
            True if sent successfully.
        """
        pass


class LogAlertChannel(AlertChannel):
    """Channel that logs alerts."""

    def send(self, alert: Alert) -> bool:
        """Send alert to logs.

        Args:
            alert: Alert to send.

        Returns:
            Always True.
        """
        logger.warning(
            f"Alert ({alert.severity.value}): {alert.title}",
            context=alert.to_dict(),
        )
        return True


class SlackAlertChannel(AlertChannel):
    """Channel that sends alerts to Slack (placeholder)."""

    def __init__(self, webhook_url: Optional[str] = None):
        """Initialize Slack channel.

        Args:
            webhook_url: Slack webhook URL.
        """
        self.webhook_url = webhook_url

    def send(self, alert: Alert) -> bool:
        """Send alert to Slack.

        Args:
            alert: Alert to send.

        Returns:
            True if sent successfully.
        """
        if not self.webhook_url:
            logger.warning("Slack webhook URL not configured")
            return False

        # In production, this would send to Slack
        # For now, just log
        logger.info(
            f"[SLACK] {alert.title}: {alert.message}",
            context={"severity": alert.severity.value},
        )
        return True


class WebhookAlertChannel(AlertChannel):
    """Channel that sends alerts to webhook (placeholder)."""

    def __init__(self, webhook_url: str):
        """Initialize webhook channel.

        Args:
            webhook_url: Webhook URL.
        """
        self.webhook_url = webhook_url

    def send(self, alert: Alert) -> bool:
        """Send alert to webhook.

        Args:
            alert: Alert to send.

        Returns:
            True if sent successfully.
        """
        # In production, this would send HTTP POST to webhook
        # For now, just log
        logger.info(
            f"[WEBHOOK] Posting to {self.webhook_url}",
            context=alert.to_dict(),
        )
        return True


class EmailAlertChannel(AlertChannel):
    """Channel that sends alerts via email (placeholder)."""

    def __init__(self, smtp_server: str, from_addr: str, to_addrs: list):
        """Initialize email channel.

        Args:
            smtp_server: SMTP server address.
            from_addr: From email address.
            to_addrs: List of recipient addresses.
        """
        self.smtp_server = smtp_server
        self.from_addr = from_addr
        self.to_addrs = to_addrs

    def send(self, alert: Alert) -> bool:
        """Send alert via email.

        Args:
            alert: Alert to send.

        Returns:
            True if sent successfully.
        """
        # In production, this would send email
        # For now, just log
        logger.info(
            f"[EMAIL] Sending to {self.to_addrs}",
            context=alert.to_dict(),
        )
        return True
