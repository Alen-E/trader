"""
Error Handling and Structured Logging for API Gateway
Ensures secure error responses and comprehensive audit logging
"""

from typing import Optional, Dict, Any
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from datetime import datetime
import logging
import json
import traceback
import uuid

logger = logging.getLogger(__name__)


class RequestID:
    """Request ID context for tracing."""
    
    _request_ids: Dict[str, str] = {}
    
    @staticmethod
    def generate() -> str:
        """Generate unique request ID."""
        return str(uuid.uuid4())[:8]
    
    @staticmethod
    def set_for_request(request: Request, request_id: str) -> None:
        """Associate request ID with request."""
        RequestID._request_ids[id(request)] = request_id
    
    @staticmethod
    def get_for_request(request: Request) -> str:
        """Get request ID for request."""
        return RequestID._request_ids.get(id(request), RequestID.generate())


class StructuredLogger:
    """Structured logging for API Gateway."""
    
    @staticmethod
    def log_request(
        request: Request,
        request_id: str,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None
    ):
        """Log incoming request."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "client_ip": request.client.host if request.client else "unknown",
            "user_id": user_id,
            "user_role": user_role,
        }
        logger.info(f"[REQUEST] {json.dumps(log_data)}")
    
    @staticmethod
    def log_response(
        request: Request,
        request_id: str,
        status_code: int,
        duration_ms: float,
        user_id: Optional[str] = None
    ):
        """Log outgoing response."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "user_id": user_id,
        }
        logger.info(f"[RESPONSE] {json.dumps(log_data)}")
    
    @staticmethod
    def log_error(
        request_id: str,
        error: Exception,
        user_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        """Log error securely."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "error_type": type(error).__name__,
            "error_message": str(error)[:200],  # Truncate to prevent log injection
            "user_id": user_id,
            "context": context or {},
        }
        
        if not isinstance(error, HTTPException):
            # Log full traceback for unexpected errors
            logger.error(f"[ERROR] {json.dumps(log_data)}\n{traceback.format_exc()}")
        else:
            # Log concisely for expected HTTP errors
            logger.warning(f"[ERROR] {json.dumps(log_data)}")
    
    @staticmethod
    def log_access(
        request_id: str,
        action: str,
        resource: str,
        user_id: str,
        user_role: str,
        allowed: bool
    ):
        """Log data access for audit."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "action": action,
            "resource": resource,
            "user_id": user_id,
            "user_role": user_role,
            "allowed": allowed,
        }
        logger.info(f"[AUDIT] {json.dumps(log_data)}")


class APIErrorResponse:
    """Standard API error response format."""
    
    @staticmethod
    def forbidden(message: str = "Access denied", request_id: str = None) -> JSONResponse:
        """403 Forbidden error."""
        return APIErrorResponse.create(status.HTTP_403_FORBIDDEN, message, request_id)
    
    @staticmethod
    def unauthorized(message: str = "Authentication required", request_id: str = None) -> JSONResponse:
        """401 Unauthorized error."""
        return APIErrorResponse.create(status.HTTP_401_UNAUTHORIZED, message, request_id)
    
    @staticmethod
    def not_found(message: str = "Resource not found", request_id: str = None) -> JSONResponse:
        """404 Not Found error."""
        return APIErrorResponse.create(status.HTTP_404_NOT_FOUND, message, request_id)
    
    @staticmethod
    def bad_request(message: str = "Invalid request", request_id: str = None) -> JSONResponse:
        """400 Bad Request error."""
        return APIErrorResponse.create(status.HTTP_400_BAD_REQUEST, message, request_id)
    
    @staticmethod
    def internal_server_error(request_id: str = None) -> JSONResponse:
        """500 Internal Server Error - never expose details."""
        return APIErrorResponse.create(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "An internal server error occurred",
            request_id
        )
    
    @staticmethod
    def create(
        status_code: int,
        message: str,
        request_id: Optional[str] = None
    ) -> JSONResponse:
        """Create standard error response."""
        return JSONResponse(
            status_code=status_code,
            content={
                "error": {
                    "code": status_code,
                    "message": message,
                    "request_id": request_id or "unknown",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            }
        )


class InputValidator:
    """Input validation utilities."""
    
    @staticmethod
    def is_valid_uuid(user_id: str) -> bool:
        """Validate UUID format."""
        try:
            uuid.UUID(user_id)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def is_valid_email(email: str) -> bool:
        """Validate email format."""
        if not email or "@" not in email:
            return False
        
        parts = email.split("@")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            return False
        
        if "." not in parts[1]:
            return False
        
        return True
    
    @staticmethod
    def is_valid_role(role: str) -> bool:
        """Validate user role."""
        return role in ["TRADER", "ADMIN", "COMPLIANCE"]
    
    @staticmethod
    def sanitize_string(value: str, max_length: int = 1000) -> str:
        """Sanitize string input."""
        if not isinstance(value, str):
            raise ValueError("Expected string")
        
        # Truncate
        value = value[:max_length]
        
        # Remove null bytes
        value = value.replace("\x00", "")
        
        return value.strip()
