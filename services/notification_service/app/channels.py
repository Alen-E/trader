"""Notification Channels - Email, Webhook, SMS."""

import logging
import smtplib
import os
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class EmailChannel:
    """Email notification channel."""
    
    def __init__(self):
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.sender_email = os.getenv("SENDER_EMAIL", "noreply@aitrader.com")
        self.sender_password = os.getenv("SENDER_PASSWORD", "")
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def send(self, recipient: str, subject: str, body: str) -> bool:
        """Send email notification."""
        try:
            # Create message
            msg = MIMEMultipart()
            msg["From"] = self.sender_email
            msg["To"] = recipient
            msg["Subject"] = subject
            
            # Add body
            msg.attach(MIMEText(body, "plain"))
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            logger.info(f"Email sent to {recipient}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {recipient}: {str(e)}")
            raise


class WebhookChannel:
    """Webhook notification channel."""
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def send(self, webhook_url: str, payload: dict) -> bool:
        """Send webhook notification."""
        try:
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Webhook sent to {webhook_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to send webhook to {webhook_url}: {str(e)}")
            raise


class SMSChannel:
    """SMS notification channel."""
    
    def __init__(self):
        self.api_key = os.getenv("SMS_API_KEY", "")
        self.api_url = os.getenv("SMS_API_URL", "https://api.sms.com/send")
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def send(self, phone_number: str, message: str) -> bool:
        """Send SMS notification."""
        try:
            payload = {
                "phone": phone_number,
                "message": message,
                "api_key": self.api_key
            }
            response = requests.post(self.api_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"SMS sent to {phone_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to send SMS to {phone_number}: {str(e)}")
            raise


class NotificationChannelFactory:
    """Factory for notification channels."""
    
    _channels = {
        "email": EmailChannel(),
        "webhook": WebhookChannel(),
        "sms": SMSChannel(),
    }
    
    @classmethod
    def get_channel(cls, channel_type: str):
        """Get notification channel."""
        return cls._channels.get(channel_type)
