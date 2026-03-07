"""Device fingerprinting and multi-device session management."""

import hashlib
import json
import logging
from typing import Optional, Dict, Tuple
from uuid import uuid4
from datetime import datetime, timedelta

from sqlalchemy.orm import Session
import httpx

from app.models import UserDevice, UserSession, SuspiciousLoginAttempt

logger = logging.getLogger(__name__)

# Configuration
MAX_ACTIVE_SESSIONS = 3  # Maximum concurrent sessions per user
SESSION_DURATION_DAYS = 7
GEOLOCATION_API = "https://ip-api.com/json"  # Free IP geolocation API


class DeviceFingerprint:
    """Generate and manage device fingerprints."""
    
    @staticmethod
    def generate_device_hash(user_agent: str, platform: str, device_uuid: Optional[str] = None) -> str:
        """Generate consistent device hash from user agent, platform, and UUID.
        
        Args:
            user_agent: Browser user agent string
            platform: Device platform (Windows, macOS, Linux, etc.)
            device_uuid: Optional stored device UUID for consistency
            
        Returns:
            SHA256 hash of device fingerprint
        """
        if device_uuid is None:
            device_uuid = str(uuid4())
        
        # Create consistent fingerprint
        fingerprint_data = f"{user_agent}|{platform}|{device_uuid}"
        device_hash = hashlib.sha256(fingerprint_data.encode()).hexdigest()
        
        return device_hash
    
    @staticmethod
    def parse_user_agent(user_agent: str) -> Dict[str, Optional[str]]:
        """Parse user agent string to extract browser and OS info.
        
        Args:
            user_agent: Raw user agent string
            
        Returns:
            Dictionary with browser_name, browser_version, os_name, os_version, platform
        """
        # Simple parsing (more sophisticated parsing would use user-agent library)
        ua_lower = user_agent.lower()
        
        # Detect browser
        browser_name = "Unknown"
        browser_version = None
        
        if "chrome" in ua_lower and "edg" not in ua_lower:
            browser_name = "Chrome"
            # Extract Chrome version
            parts = user_agent.split("Chrome/")
            if len(parts) > 1:
                browser_version = parts[1].split()[0]
        elif "firefox" in ua_lower:
            browser_name = "Firefox"
            parts = user_agent.split("Firefox/")
            if len(parts) > 1:
                browser_version = parts[1].split()[0]
        elif "edg" in ua_lower:
            browser_name = "Edge"
            parts = user_agent.split("Edg/")
            if len(parts) > 1:
                browser_version = parts[1].split()[0]
        elif "safari" in ua_lower:
            browser_name = "Safari"
            parts = user_agent.split("Version/")
            if len(parts) > 1:
                browser_version = parts[1].split()[0]
        elif "mobile" in ua_lower:
            browser_name = "Mobile Browser"
        
        # Detect OS
        os_name = "Unknown"
        os_version = None
        platform = "Unknown"
        
        if "windows" in ua_lower:
            os_name = "Windows"
            platform = "Windows"
            if "nt 10.0" in ua_lower:
                os_version = "10"
            elif "nt 6.1" in ua_lower:
                os_version = "7"
        elif "macintosh" in ua_lower:
            os_name = "macOS"
            platform = "macOS"
            # Extract macOS version
            parts = ua_lower.split("os x ")
            if len(parts) > 1:
                os_version = parts[1].split(")")[0].replace("_", ".")
        elif "linux" in ua_lower:
            os_name = "Linux"
            platform = "Linux"
        elif "iphone" in ua_lower or "ipad" in ua_lower:
            os_name = "iOS"
            platform = "iOS"
            parts = user_agent.split("OS ")
            if len(parts) > 1:
                os_version = parts[1].split()[0].replace("_", ".")
        elif "android" in ua_lower:
            os_name = "Android"
            platform = "Android"
            parts = ua_lower.split("android ")
            if len(parts) > 1:
                os_version = parts[1].split(";")[0]
        
        return {
            "browser_name": browser_name,
            "browser_version": browser_version,
            "os_name": os_name,
            "os_version": os_version,
            "platform": platform,
        }
    
    @staticmethod
    async def get_geolocation(ip_address: str) -> Dict[str, Optional[str]]:
        """Get geolocation info from IP address.
        
        Args:
            ip_address: User's IP address
            
        Returns:
            Dictionary with country_code, country_name, city
        """
        try:
            # Use free IP geolocation API
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(
                    f"{GEOLOCATION_API}/{ip_address}",
                    params={"fields": "countryCode,country,city"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "country_code": data.get("countryCode"),
                        "country_name": data.get("country"),
                        "city": data.get("city"),
                    }
        except Exception as e:
            logger.warning(f"Failed to get geolocation for {ip_address}: {str(e)}")
        
        return {
            "country_code": None,
            "country_name": None,
            "city": None,
        }


class SessionManager:
    """Manage user sessions across devices."""
    
    @staticmethod
    def get_or_create_device(
        user_id: str,
        user_agent: str,
        platform: str,
        ip_address: str,
        db: Session
    ) -> Tuple[UserDevice, bool]:
        """Get or create device record.
        
        Args:
            user_id: User ID
            user_agent: Browser user agent
            platform: Device platform
            ip_address: User's IP address
            db: Database session
            
        Returns:
            Tuple of (UserDevice, is_new_device)
        """
        # Generate device hash
        device_hash = DeviceFingerprint.generate_device_hash(user_agent, platform)
        
        # Check if device exists
        device = db.query(UserDevice).filter(
            UserDevice.device_hash == device_hash,
            UserDevice.user_id == user_id
        ).first()
        
        is_new_device = device is None
        
        if not device:
            # Create new device record
            ua_info = DeviceFingerprint.parse_user_agent(user_agent)
            
            device = UserDevice(
                device_id=str(uuid4()),
                user_id=user_id,
                user_agent=user_agent[:512],
                platform=platform,
                device_hash=device_hash,
                last_ip_address=ip_address,
                browser_name=ua_info.get("browser_name"),
                browser_version=ua_info.get("browser_version"),
                os_name=ua_info.get("os_name"),
                os_version=ua_info.get("os_version"),
                device_name=SessionManager._generate_device_name(ua_info),
            )
            db.add(device)
            db.flush()
        else:
            # Update last activity
            device.last_activity_at = datetime.utcnow()
            device.last_ip_address = ip_address
        
        return device, is_new_device
    
    @staticmethod
    def _generate_device_name(ua_info: Dict) -> str:
        """Generate user-friendly device name from parsed user agent.
        
        Args:
            ua_info: Parsed user agent information
            
        Returns:
            Friendly device name (e.g., "Chrome on Windows 10")
        """
        browser = ua_info.get("browser_name", "Unknown")
        os = ua_info.get("os_name", "Unknown")
        os_version = ua_info.get("os_version")
        
        if os_version:
            return f"{browser} on {os} {os_version}"
        else:
            return f"{browser} on {os}"
    
    @staticmethod
    def create_session(
        user_id: str,
        device: UserDevice,
        refresh_token_hash: str,
        ip_address: str,
        country_code: Optional[str],
        country_name: Optional[str],
        city: Optional[str],
        db: Session
    ) -> UserSession:
        """Create new user session.
        
        Args:
            user_id: User ID
            device: UserDevice record
            refresh_token_hash: Hash of refresh token
            ip_address: User's IP address
            country_code: Country code
            country_name: Country name
            city: City name
            db: Database session
            
        Returns:
            Created UserSession
        """
        session = UserSession(
            session_id=str(uuid4()),
            user_id=user_id,
            device_id=device.device_id,
            refresh_token_hash=refresh_token_hash,
            ip_address=ip_address,
            country_code=country_code,
            country_name=country_name,
            city=city,
            is_active=True,
            expires_at=datetime.utcnow() + timedelta(days=SESSION_DURATION_DAYS),
        )
        db.add(session)
        db.flush()
        return session
    
    @staticmethod
    def enforce_session_limit(user_id: str, db: Session) -> Optional[UserSession]:
        """Enforce MAX_ACTIVE_SESSIONS limit by invalidating oldest session.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Invalidated session if limit exceeded, None otherwise
        """
        # Count active sessions
        active_count = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        ).count()
        
        if active_count >= MAX_ACTIVE_SESSIONS:
            # Invalidate oldest session
            oldest_session = db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active == True,
                UserSession.expires_at > datetime.utcnow()
            ).order_by(UserSession.created_at.asc()).first()
            
            if oldest_session:
                oldest_session.is_active = False
                db.flush()
                logger.info(f"Invalidated oldest session for user {user_id} due to limit")
                return oldest_session
        
        return None
    
    @staticmethod
    def get_active_sessions(user_id: str, db: Session) -> list:
        """Get all active sessions for user.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            List of active UserSession records
        """
        return db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        ).order_by(UserSession.created_at.desc()).all()
    
    @staticmethod
    def invalidate_session(session_id: str, db: Session) -> bool:
        """Invalidate specific session.
        
        Args:
            session_id: Session ID to invalidate
            db: Database session
            
        Returns:
            True if session invalidated, False if not found
        """
        session = db.query(UserSession).filter(UserSession.session_id == session_id).first()
        if session:
            session.is_active = False
            db.flush()
            logger.info(f"Invalidated session {session_id}")
            return True
        return False
    
    @staticmethod
    def invalidate_all_user_sessions(user_id: str, db: Session) -> int:
        """Invalidate all sessions for user (e.g., on password change).
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Number of sessions invalidated
        """
        count = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).update({"is_active": False})
        db.flush()
        logger.info(f"Invalidated all sessions for user {user_id}")
        return count


class SuspiciousLoginDetector:
    """Detect suspicious login attempts."""
    
    @staticmethod
    def detect_suspicious_login(
        user_id: str,
        device_id: str,
        new_country_code: Optional[str],
        existing_country_code: Optional[str],
        is_new_device: bool,
        db: Session
    ) -> Optional[Tuple[str, str]]:  # (reason, severity)
        """Detect suspicious login patterns.
        
        Args:
            user_id: User ID
            device_id: Device ID
            new_country_code: Country from new login
            existing_country_code: User's last known country
            is_new_device: Whether this is a new device
            db: Database session
            
        Returns:
            Tuple of (detection_reason, severity) if suspicious, None otherwise
        """
        
        # Check for geolocation change
        if (new_country_code and existing_country_code and 
            new_country_code != existing_country_code):
            
            # Check if rapid travel is possible
            device = db.query(UserDevice).filter(UserDevice.device_id == device_id).first()
            if device and device.last_login_at:
                time_since_last = datetime.utcnow() - device.last_login_at
                
                # If logged in more than 7 hours ago from different country, likely suspicious
                if time_since_last.total_seconds() < 7 * 3600:
                    return ("impossible_travel", "HIGH")
                else:
                    return ("new_country", "MEDIUM")
        
        # Check for new device
        if is_new_device:
            # Check for multiple new device logins in short time
            recent_new_devices = db.query(UserDevice).filter(
                UserDevice.user_id == user_id,
                UserDevice.created_at > datetime.utcnow() - timedelta(hours=24)
            ).count()
            
            if recent_new_devices > 2:
                return ("multiple_new_devices", "HIGH")
            else:
                return ("new_device", "MEDIUM")
        
        return None
    
    @staticmethod
    def create_suspicious_login_record(
        user_id: str,
        device_id: Optional[str],
        detection_reason: str,
        severity: str,
        ip_address: Optional[str],
        country_code: Optional[str],
        country_name: Optional[str],
        user_agent: Optional[str],
        db: Session
    ) -> SuspiciousLoginAttempt:
        """Create suspicious login attempt record.
        
        Args:
            user_id: User ID
            device_id: Device ID (optional)
            detection_reason: Reason for suspicion
            severity: Severity level (LOW, MEDIUM, HIGH, CRITICAL)
            ip_address: User's IP address
            country_code: Country code
            country_name: Country name
            user_agent: User agent string
            db: Database session
            
        Returns:
            Created SuspiciousLoginAttempt
        """
        attempt = SuspiciousLoginAttempt(
            id=str(uuid4()),
            user_id=user_id,
            device_id=device_id,
            detection_reason=detection_reason,
            severity=severity,
            ip_address=ip_address,
            country_code=country_code,
            country_name=country_name,
            user_agent=user_agent[:512] if user_agent else None,
            is_resolved=False,
        )
        db.add(attempt)
        db.flush()
        return attempt
