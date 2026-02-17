"""Execution service exceptions."""

from typing import Any, Dict, Optional


class ExecutionError(Exception):
    """Base execution service exception."""

    http_status: int = 500
    error_code: str = "EXECUTION_ERROR"

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        http_status: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        """Initialize exception.

        Args:
            message: Error message
            error_code: Machine-readable error code
            http_status: HTTP status code
            details: Additional context
        """
        self.message = message
        self.error_code = error_code or self.error_code
        self.http_status = http_status or self.http_status
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class OrderValidationError(ExecutionError):
    """Order validation failed."""

    http_status = 400
    error_code = "ORDER_INVALID"


class InsufficientBalanceError(ExecutionError):
    """Insufficient balance for order."""

    http_status = 400
    error_code = "INSUFFICIENT_BALANCE"


class InvalidSymbolError(ExecutionError):
    """Invalid trading symbol."""

    http_status = 400
    error_code = "INVALID_SYMBOL"


class InvalidOrderStatusError(ExecutionError):
    """Invalid order status transition."""

    http_status = 400
    error_code = "INVALID_ORDER_STATUS"


class OrderNotFoundError(ExecutionError):
    """Order not found."""

    http_status = 404
    error_code = "ORDER_NOT_FOUND"


class BrokerExecutionError(ExecutionError):
    """Broker execution failed."""

    http_status = 500
    error_code = "BROKER_EXECUTION_ERROR"


class IdempotencyError(ExecutionError):
    """Idempotency conflict."""

    http_status = 409
    error_code = "IDEMPOTENCY_ERROR"


class LiveTradingDisabledError(ExecutionError):
    """Live trading is disabled."""

    http_status = 403
    error_code = "LIVE_TRADING_DISABLED"


class StorageError(ExecutionError):
    """Storage operation failed."""

    http_status = 500
    error_code = "STORAGE_ERROR"


class StateConsistencyError(ExecutionError):
    """State consistency violation."""

    http_status = 500
    error_code = "STATE_CONSISTENCY_ERROR"
