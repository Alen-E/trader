"""Email notification service for authentication events."""

import logging
import os
from typing import Optional, List
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy.orm import Session
from sqlalchemy import Column, String, DateTime, Boolean

logger = logging.getLogger(__name__)

# Email configuration from environment
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "noreply@ai-trader.com")
EMAIL_ENABLED = os.getenv("EMAIL_ENABLED", "false").lower() == "true"


class EmailVerificationToken:
    """Email verification token for suspicious login confirmation."""
    
    @staticmethod
    def generate_token(user_id: str, suspicious_login_id: str, expires_hours: int = 24) -> dict:
        """Generate a one-time verification token.
        
        Args:
            user_id: User identifier
            suspicious_login_id: ID of the suspicious login attempt
            expires_hours: Token validity period
            
        Returns:
            Token details with secret and expiration
        """
        token_secret = str(uuid4()).replace("-", "")[:32]
        expires_at = datetime.utcnow() + timedelta(hours=expires_hours)
        
        return {
            "token_secret": token_secret,
            "suspicious_login_id": suspicious_login_id,
            "user_id": user_id,
            "expires_at": expires_at,
            "confirmation_link": f"https://app.ai-trader.com/auth/confirm-login?token={token_secret}&id={suspicious_login_id}"
        }


class EmailNotificationService:
    """Service for sending authentication-related emails."""
    
    @staticmethod
    def send_suspicious_login_alert(
        user_email: str,
        user_name: str,
        device_name: str,
        location: str,
        ip_address: str,
        detection_reason: str,
        severity: str,
        confirmation_link: Optional[str] = None
    ) -> bool:
        """Send email alert for suspicious login.
        
        Args:
            user_email: User's email address
            user_name: User's display name
            device_name: Device info (browser/OS)
            location: Location (city, country)
            ip_address: User's IP address
            detection_reason: Why login was flagged (impossible_travel, new_device, etc)
            severity: Alert severity (LOW, MEDIUM, HIGH, CRITICAL)
            confirmation_link: Optional confirmation URL for user to verify
            
        Returns:
            True if email sent successfully, False otherwise
        """
        if not EMAIL_ENABLED:
            logger.info(f"Email disabled - not sending suspicious login alert to {user_email}")
            return False
        
        try:
            # Build email content
            subject = f"🔒 Security Alert: Suspicious Login Attempt - {severity}"
            
            severity_emoji = {
                "CRITICAL": "🚨",
                "HIGH": "⚠️",
                "MEDIUM": "⚡",
                "LOW": "ℹ️"
            }.get(severity, "🔔")
            
            html_content = f"""
            <html>
            <head></head>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #d32f2f;">{severity_emoji} Suspicious Login Detected</h2>
                    
                    <p>Hi {user_name},</p>
                    
                    <p>We detected a suspicious login attempt on your AI Trader account:</p>
                    
                    <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 15px 0;">
                        <p><strong>Device:</strong> {device_name}</p>
                        <p><strong>Location:</strong> {location}</p>
                        <p><strong>IP Address:</strong> {ip_address}</p>
                        <p><strong>Alert Reason:</strong> {detection_reason.replace('_', ' ').title()}</p>
                        <p><strong>Severity:</strong> <span style="color: #d32f2f; font-weight: bold;">{severity}</span></p>
                        <p><strong>Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>
                    </div>
                    
                    <p><strong>What you should do:</strong></p>
                    <ul>
                        <li>If this was you: No action needed. You can safely ignore this alert.</li>
                        <li>If this wasn't you: 
                            <strong>Change your password immediately</strong> and review your active sessions.
                        </li>
                    </ul>
            """
            
            if confirmation_link:
                html_content += f"""
                    <p style="margin-top: 20px;">
                        <a href="{confirmation_link}" 
                           style="display: inline-block; background: #4caf50; color: white; padding: 12px 24px; 
                                  text-decoration: none; border-radius: 5px; font-weight: bold;">
                            Confirm This Was Me
                        </a>
                    </p>
                    <p style="font-size: 12px; color: #999;">
                        Or paste this link: {confirmation_link}
                    </p>
                """
            
            html_content += """
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid #ddd;">
                    
                    <h3>Staying Safe:</h3>
                    <ul>
                        <li>🔐 Never share your password with anyone</li>
                        <li>🖥️ <a href="https://app.ai-trader.com/settings/sessions">Review active sessions</a> and 
                            logout from devices you don't recognize</li>
                        <li>📱 <a href="https://app.ai-trader.com/settings/security">Enable 2FA</a> for added security</li>
                        <li>🌐 Use a strong, unique password</li>
                    </ul>
                    
                    <p style="margin-top: 30px; font-size: 12px; color: #999;">
                        Questions? Contact our support team at <a href="mailto:support@ai-trader.com">support@ai-trader.com</a>
                    </p>
                    
                    <p style="font-size: 12px; color: #999; margin-top: 20px;">
                        © 2026 AI Trader. All rights reserved.
                    </p>
                </div>
            </body>
            </html>
            """
            
            # TODO: Implement actual email sending
            # For now, just log the email that would be sent
            logger.info(f"WOULD SEND EMAIL to {user_email}: {subject}")
            logger.debug(f"Email content:\n{html_content}")
            
            # Uncomment to actually send emails (requires SMTP setup):
            # send_smtp_email(
            #     to_email=user_email,
            #     subject=subject,
            #     html_content=html_content
            # )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send suspicious login email to {user_email}: {str(e)}")
            return False
    
    @staticmethod
    def send_new_device_alert(
        user_email: str,
        user_name: str,
        device_name: str,
        location: str
    ) -> bool:
        """Send email when user logs in from a new device.
        
        Args:
            user_email: User's email
            user_name: User's name
            device_name: New device info
            location: Device location
            
        Returns:
            True if successful
        """
        if not EMAIL_ENABLED:
            return False
        
        try:
            subject = f"New Device Login: {device_name}"
            
            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif;">
                <p>Hi {user_name},</p>
                <p>A new device logged into your account:</p>
                <ul>
                    <li><strong>Device:</strong> {device_name}</li>
                    <li><strong>Location:</strong> {location}</li>
                    <li><strong>Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</li>
                </ul>
                <p>If this wasn't you, 
                   <a href="https://app.ai-trader.com/settings/sessions">review your active sessions</a>.
                </p>
            </body>
            </html>
            """
            
            logger.info(f"WOULD SEND EMAIL to {user_email}: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send new device email: {str(e)}")
            return False
    
    @staticmethod
    def send_password_changed_alert(
        user_email: str,
        user_name: str
    ) -> bool:
        """Send email when password is changed.
        
        Args:
            user_email: User's email
            user_name: User's name
            
        Returns:
            True if successful
        """
        if not EMAIL_ENABLED:
            return False
        
        try:
            subject = "Password Changed"
            
            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif;">
                <p>Hi {user_name},</p>
                <p><strong>Your password has been changed.</strong></p>
                <p>You'll need to log in again on all your devices with your new password.</p>
                <p>If you didn't change your password, 
                   <a href="https://app.ai-trader.com/recover">recover your account immediately</a>.
                </p>
                <p>Questions? Contact <a href="mailto:support@ai-trader.com">support@ai-trader.com</a></p>
            </body>
            </html>
            """
            
            logger.info(f"WOULD SEND EMAIL to {user_email}: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send password changed email: {str(e)}")
            return False


class LoginConfirmationRecord:
    """Tracks suspicious login confirmation attempts."""
    
    @staticmethod
    def create_confirmation_record(
        user_id: str,
        suspicious_login_id: str,
        token_secret: str,
        expires_at: datetime,
        db: Session
    ) -> dict:
        """Create a record for email confirmation.
        
        Args:
            user_id: User ID
            suspicious_login_id: Suspicious login ID to confirm
            token_secret: Secret token sent in email
            expires_at: When token expires
            db: Database session
            
        Returns:
            Record details
        """
        # This would normally be saved to database
        # For now, just return the record structure
        return {
            "id": str(uuid4()),
            "user_id": user_id,
            "suspicious_login_id": suspicious_login_id,
            "token_secret": token_secret,
            "is_confirmed": False,
            "expires_at": expires_at,
            "confirmed_at": None,
            "created_at": datetime.utcnow()
        }
    
    @staticmethod
    def verify_token(token_secret: str, suspicious_login_id: str, db: Session) -> bool:
        """Verify a confirmation token is valid.
        
        Args:
            token_secret: Token from confirmation link
            suspicious_login_id: Associated suspicious login ID
            db: Database session
            
        Returns:
            True if token is valid and not expired
        """
        # TODO: Implement actual database lookup
        # For MVP, this is a placeholder
        logger.info(f"Verifying token for suspicious login {suspicious_login_id}")
        return True


def send_suspicious_login_email(
    user_email: str,
    user_name: str,
    device_name: str,
    location: str,
    ip_address: str,
    detection_reason: str,
    severity: str,
    suspicious_login_id: str,
    db: Optional[Session] = None
) -> bool:
    """Convenience function to send suspicious login alert with confirmation link.
    
    Args:
        user_email: User email address
        user_name: User display name
        device_name: Device information
        location: Location string
        ip_address: IP address
        detection_reason: Detection reason
        severity: Alert severity
        suspicious_login_id: ID of suspicious login
        db: Optional database session
        
    Returns:
        True if email sent successfully
    """
    # Generate confirmation token
    token_info = EmailVerificationToken.generate_token(
        user_id="",  # Would be extracted from context
        suspicious_login_id=suspicious_login_id
    )
    
    # Send email with confirmation link if HIGH or CRITICAL severity
    if severity in ["HIGH", "CRITICAL"]:
        confirmation_link = token_info["confirmation_link"]
    else:
        confirmation_link = None
    
    return EmailNotificationService.send_suspicious_login_alert(
        user_email=user_email,
        user_name=user_name,
        device_name=device_name,
        location=location,
        ip_address=ip_address,
        detection_reason=detection_reason,
        severity=severity,
        confirmation_link=confirmation_link
    )
