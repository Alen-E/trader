"""Notification Service Client for integration."""

import logging
import httpx
import os
from typing import Optional

logger = logging.getLogger(__name__)


class NotificationClient:
    """Client for sending notifications via the Notification Service."""
    
    def __init__(self, base_url: str = None):
        """Initialize notification client."""
        self.base_url = base_url or os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8015")
        self.client = httpx.Client(base_url=self.base_url, timeout=10.0)
    
    def send_deposit_notification(
        self,
        user_id: str,
        recipient_email: str,
        amount: str,
        currency: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Send deposit confirmed notification."""
        try:
            payload = {
                "user_id": user_id,
                "trigger_type": "deposit_confirmed",
                "channel": "email",
                "recipient": recipient_email,
                "subject": "Deposit Confirmed",
                "body": f"Your deposit of {amount} {currency} has been confirmed.",
                "idempotency_key": idempotency_key or f"deposit-{user_id}-{amount}"
            }
            response = self.client.post("/api/notifications/create", json=payload)
            response.raise_for_status()
            logger.info(f"Deposit notification sent for user {user_id}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to send deposit notification: {str(e)}")
            raise
    
    def send_withdrawal_notification(
        self,
        user_id: str,
        recipient_email: str,
        amount: str,
        currency: str,
        address: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Send withdrawal executed notification."""
        try:
            payload = {
                "user_id": user_id,
                "trigger_type": "withdrawal_executed",
                "channel": "email",
                "recipient": recipient_email,
                "subject": "Withdrawal Executed",
                "body": f"Your withdrawal of {amount} {currency} to {address} has been executed.",
                "idempotency_key": idempotency_key or f"withdrawal-{user_id}-{amount}"
            }
            response = self.client.post("/api/notifications/create", json=payload)
            response.raise_for_status()
            logger.info(f"Withdrawal notification sent for user {user_id}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to send withdrawal notification: {str(e)}")
            raise
    
    def send_trade_notification(
        self,
        user_id: str,
        recipient_email: str,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Send trade completed notification."""
        try:
            payload = {
                "user_id": user_id,
                "trigger_type": "trade_completed",
                "channel": "email",
                "recipient": recipient_email,
                "subject": "Trade Completed",
                "body": f"Your {side} order for {quantity} {symbol} at {price} has been completed.",
                "idempotency_key": idempotency_key or f"trade-{user_id}-{symbol}"
            }
            response = self.client.post("/api/notifications/create", json=payload)
            response.raise_for_status()
            logger.info(f"Trade notification sent for user {user_id}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to send trade notification: {str(e)}")
            raise
    
    def send_fee_notification(
        self,
        user_id: str,
        recipient_email: str,
        amount: str,
        currency: str,
        reason: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Send fee deducted notification."""
        try:
            payload = {
                "user_id": user_id,
                "trigger_type": "fee_deducted",
                "channel": "email",
                "recipient": recipient_email,
                "subject": "Fee Deducted",
                "body": f"A fee of {amount} {currency} has been deducted. Reason: {reason}",
                "idempotency_key": idempotency_key or f"fee-{user_id}-{reason}"
            }
            response = self.client.post("/api/notifications/create", json=payload)
            response.raise_for_status()
            logger.info(f"Fee notification sent for user {user_id}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to send fee notification: {str(e)}")
            raise
    
    def send_security_alert(
        self,
        user_id: str,
        recipient_email: str,
        alert_type: str,
        description: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Send security alert notification."""
        try:
            payload = {
                "user_id": user_id,
                "trigger_type": "security_alert",
                "channel": "email",
                "recipient": recipient_email,
                "subject": f"Security Alert: {alert_type}",
                "body": description,
                "idempotency_key": idempotency_key or f"alert-{user_id}-{alert_type}"
            }
            response = self.client.post("/api/notifications/create", json=payload)
            response.raise_for_status()
            logger.info(f"Security alert sent for user {user_id}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to send security alert: {str(e)}")
            raise
    
    def send_webhook_notification(
        self,
        user_id: str,
        webhook_url: str,
        trigger_type: str,
        message: str,
        idempotency_key: Optional[str] = None
    ) -> dict:
        """Send webhook notification."""
        try:
            payload = {
                "user_id": user_id,
                "trigger_type": trigger_type,
                "channel": "webhook",
                "recipient": webhook_url,
                "body": message,
                "idempotency_key": idempotency_key or f"webhook-{user_id}-{trigger_type}"
            }
            response = self.client.post("/api/notifications/create", json=payload)
            response.raise_for_status()
            logger.info(f"Webhook notification sent to {webhook_url}")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {str(e)}")
            raise
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()


# Singleton instance for use across services
_notification_client = None


def get_notification_client() -> NotificationClient:
    """Get or create notification client singleton."""
    global _notification_client
    if _notification_client is None:
        _notification_client = NotificationClient()
    return _notification_client
