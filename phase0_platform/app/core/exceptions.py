"""
Phase 0 Exception Hierarchy

All exceptions in the platform inherit from PlatformError.
Each exception has:
- error_code: Unique identifier
- message: Clear description
- JSON serialization support
"""

from typing import Any, Dict, Optional


class PlatformError(Exception):
    """Base exception for all Phase 0 errors."""

    error_code: str = "PLATFORM_ERROR"
    http_status: int = 500

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize a PlatformError.

        Args:
            message: Error description
            error_code: Custom error code (overrides class default)
            details: Additional context
        """
        self.message = message
        self.error_code = error_code or self.__class__.error_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize error to dictionary (JSON-safe)."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }

    def __str__(self) -> str:
        return f"{self.error_code}: {self.message}"


class ConfigError(PlatformError):
    """Configuration validation failed."""

    error_code = "CONFIG_ERROR"
    http_status = 500

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, error_code="CONFIG_ERROR", details=details)


class ValidationError(PlatformError):
    """Data validation failed."""

    error_code = "VALIDATION_ERROR"
    http_status = 400

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, error_code="VALIDATION_ERROR", details=details)


class SecurityError(PlatformError):
    """Security check failed (auth, HMAC, etc)."""

    error_code = "SECURITY_ERROR"
    http_status = 403

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, error_code="SECURITY_ERROR", details=details)


class DependencyError(PlatformError):
    """Required dependency missing or unavailable."""

    error_code = "DEPENDENCY_ERROR"
    http_status = 503

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, error_code="DEPENDENCY_ERROR", details=details)


class TimeoutError(PlatformError):
    """Operation timed out."""

    error_code = "TIMEOUT_ERROR"
    http_status = 504

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, error_code="TIMEOUT_ERROR", details=details)


class AuthenticationError(SecurityError):
    """Authentication failed."""

    error_code = "AUTHENTICATION_ERROR"
    http_status = 401
