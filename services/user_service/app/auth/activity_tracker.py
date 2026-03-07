"""Session activity tracking middleware."""

import logging
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Request
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class ActivityTracker:
    """Tracks user session activity and enforces timeouts."""

    SESSION_TIMEOUT_MINUTES = 30  # Session expires after 30 minutes of inactivity
    IDLE_WARNING_MINUTES = 25     # Warn user at 25 minutes idle
    ACTIVITY_UPDATE_INTERVAL_SECONDS = 10  # Update DB every 10 seconds max

    @staticmethod
    def extract_user_from_token(token: str) -> Optional[dict]:
        """Extract user info from JWT token."""
        try:
            from app.auth.jwt import verify_jwt_token
            payload = verify_jwt_token(token)
            return payload
        except Exception as e:
            logger.debug(f"Failed to extract user from token: {e}")
            return None

    @staticmethod
    def get_user_id_from_request(request: Request) -> Optional[str]:
        """Extract user_id from request Authorization header."""
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None
        
        token = auth_header.replace("Bearer ", "").strip()
        user_data = ActivityTracker.extract_user_from_token(token)
        
        if user_data:
            return user_data.get("user_id")
        return None

    @staticmethod
    def update_session_activity(user_id: str, db: Session) -> bool:
        """Update last_activity_at for user's active sessions."""
        try:
            from app.models import UserSession, UserDevice
            
            # Find all active sessions for user
            now = datetime.utcnow()
            sessions = db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active == True
            ).all()
            
            if not sessions:
                return False
            
            updated_count = 0
            for session in sessions:
                session.last_activity_at = now
                
                # Update device activity too
                if session.device_id:
                    device = db.query(UserDevice).filter(
                        UserDevice.device_id == session.device_id
                    ).first()
                    if device:
                        device.last_activity_at = now
                
                updated_count += 1
            
            db.commit()
            logger.debug(f"Updated activity for user {user_id}: {updated_count} sessions")
            return True
            
        except Exception as e:
            logger.error(f"Error updating session activity: {e}")
            db.rollback()
            return False

    @staticmethod
    def check_session_timeout(user_id: str, db: Session) -> tuple[bool, Optional[str]]:
        """
        Check if any user sessions have timed out.
        
        Returns:
            (is_valid, error_message)
            - (True, None) if session is valid
            - (False, "message") if session timed out
        """
        try:
            from app.models import UserSession
            
            now = datetime.utcnow()
            timeout_threshold = now - timedelta(minutes=ActivityTracker.SESSION_TIMEOUT_MINUTES)
            warning_threshold = now - timedelta(minutes=ActivityTracker.IDLE_WARNING_MINUTES)
            
            # Find active sessions
            sessions = db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active == True
            ).all()
            
            if not sessions:
                return False, "No active sessions found"
            
            # Check each session
            for session in sessions:
                last_activity = session.last_activity_at
                
                # Session timeout
                if last_activity < timeout_threshold:
                    session.is_active = False
                    db.commit()
                    logger.warning(
                        f"Session {session.session_id} timed out for user {user_id} "
                        f"(inactive for {ActivityTracker.SESSION_TIMEOUT_MINUTES} minutes)"
                    )
                    return False, (
                        f"Session expired due to inactivity. "
                        f"Please log in again."
                    )
                
                # Idle warning (but still valid)
                if last_activity < warning_threshold:
                    logger.info(
                        f"Session {session.session_id} idle warning for user {user_id} "
                        f"({ActivityTracker.IDLE_WARNING_MINUTES} minutes idle)"
                    )
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error checking session timeout: {e}")
            return False, "Error validating session"

    @staticmethod
    def get_activity_stats(user_id: str, db: Session) -> dict:
        """Get activity statistics for user's sessions."""
        try:
            from app.models import UserSession, UserDevice
            
            now = datetime.utcnow()
            stats = {
                "user_id": user_id,
                "total_sessions": 0,
                "active_sessions": 0,
                "idle_sessions": 0,
                "sessions": []
            }
            
            sessions = db.query(UserSession).filter(
                UserSession.user_id == user_id
            ).all()
            
            stats["total_sessions"] = len(sessions)
            
            for session in sessions:
                if not session.is_active:
                    continue
                
                stats["active_sessions"] += 1
                
                # Calculate idle duration
                idle_duration = (now - session.last_activity_at).total_seconds() / 60
                will_timeout_in = ActivityTracker.SESSION_TIMEOUT_MINUTES - idle_duration
                
                # Get device info
                device = db.query(UserDevice).filter(
                    UserDevice.device_id == session.device_id
                ).first()
                
                session_info = {
                    "session_id": session.session_id,
                    "device_id": session.device_id,
                    "device_name": device.device_name if device else "Unknown",
                    "location": f"{session.city or 'Unknown'}, {session.country_name or 'Unknown'}",
                    "ip_address": session.ip_address,
                    "created_at": session.created_at.isoformat() if session.created_at else None,
                    "last_activity_at": session.last_activity_at.isoformat() if session.last_activity_at else None,
                    "expires_at": session.expires_at.isoformat() if session.expires_at else None,
                    "idle_duration_minutes": round(idle_duration, 2),
                    "will_timeout_in_minutes": round(max(0, will_timeout_in), 2),
                    "is_idle": idle_duration > ActivityTracker.IDLE_WARNING_MINUTES,
                    "is_active": session.is_active
                }
                
                # Count idle sessions
                if session_info["is_idle"]:
                    stats["idle_sessions"] += 1
                
                stats["sessions"].append(session_info)
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting activity stats: {e}")
            return {
                "user_id": user_id,
                "error": str(e),
                "total_sessions": 0,
                "active_sessions": 0,
                "idle_sessions": 0,
                "sessions": []
            }

    @staticmethod
    def logout_idle_sessions(user_id: str, db: Session) -> int:
        """Logout all idle sessions for user."""
        try:
            from app.models import UserSession
            
            now = datetime.utcnow()
            timeout_threshold = now - timedelta(minutes=ActivityTracker.SESSION_TIMEOUT_MINUTES)
            
            # Find and deactivate timed-out sessions
            timed_out = db.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active == True,
                UserSession.last_activity_at < timeout_threshold
            ).all()
            
            count = 0
            for session in timed_out:
                session.is_active = False
                count += 1
                logger.info(
                    f"Deactivated idle session {session.session_id} for user {user_id}"
                )
            
            db.commit()
            return count
            
        except Exception as e:
            logger.error(f"Error logging out idle sessions: {e}")
            db.rollback()
            return 0
