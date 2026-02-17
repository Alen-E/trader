"""Circuit breaker for protecting against extreme market conditions."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

from observability.logging import get_logger


logger = get_logger(__name__)


class CircuitBreakerState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"      # Broken, blocking trades
    HALF_OPEN = "half_open"  # Recovery mode


@dataclass
class CircuitBreaker:
    """Circuit breaker for a symbol."""

    symbol: str
    state: CircuitBreakerState = CircuitBreakerState.CLOSED
    failure_count: int = 0
    failure_threshold: int = 3
    success_count: int = 0
    success_threshold: int = 2
    timeout_duration: timedelta = field(default_factory=lambda: timedelta(seconds=60))
    last_failure_time: Optional[datetime] = None
    opened_at: Optional[datetime] = None
    reason: Optional[str] = None

    def record_failure(self, reason: str = "") -> None:
        """Record a failure.

        Args:
            reason: Failure reason.
        """
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        self.reason = reason
        self.success_count = 0

        if self.failure_count >= self.failure_threshold:
            self._open()

    def record_success(self) -> None:
        """Record a success."""
        self.failure_count = 0

        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._close()

    def _open(self) -> None:
        """Open the circuit."""
        self.state = CircuitBreakerState.OPEN
        self.opened_at = datetime.utcnow()
        logger.warning(
            f"Circuit breaker opened for {self.symbol}",
            context={"symbol": self.symbol, "reason": self.reason},
        )

    def _close(self) -> None:
        """Close the circuit."""
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        logger.info(
            f"Circuit breaker closed for {self.symbol}",
            context={"symbol": self.symbol},
        )

    def _half_open(self) -> None:
        """Transition to half-open state."""
        self.state = CircuitBreakerState.HALF_OPEN
        self.success_count = 0
        logger.info(
            f"Circuit breaker half-open for {self.symbol}",
            context={"symbol": self.symbol},
        )

    def check_timeout(self) -> None:
        """Check if timeout has elapsed and transition to half-open."""
        if self.state != CircuitBreakerState.OPEN:
            return

        if datetime.utcnow() - self.opened_at >= self.timeout_duration:
            self._half_open()

    def is_available(self) -> bool:
        """Check if circuit allows trades.

        Returns:
            True if trading is allowed.
        """
        self.check_timeout()
        return self.state != CircuitBreakerState.OPEN


class CircuitBreakerManager:
    """Manager for circuit breakers per symbol."""

    def __init__(self):
        """Initialize circuit breaker manager."""
        self.breakers: dict = {}

    def get_or_create(self, symbol: str) -> CircuitBreaker:
        """Get or create circuit breaker for symbol.

        Args:
            symbol: Trading symbol.

        Returns:
            CircuitBreaker instance.
        """
        if symbol not in self.breakers:
            self.breakers[symbol] = CircuitBreaker(symbol=symbol)
        return self.breakers[symbol]

    def record_failure(self, symbol: str, reason: str = "") -> None:
        """Record a failure for a symbol.

        Args:
            symbol: Trading symbol.
            reason: Failure reason.
        """
        breaker = self.get_or_create(symbol)
        breaker.record_failure(reason)

    def record_success(self, symbol: str) -> None:
        """Record a success for a symbol.

        Args:
            symbol: Trading symbol.
        """
        breaker = self.get_or_create(symbol)
        breaker.record_success()

    def is_available(self, symbol: str) -> bool:
        """Check if trading is available for symbol.

        Args:
            symbol: Trading symbol.

        Returns:
            True if trading is allowed.
        """
        breaker = self.get_or_create(symbol)
        return breaker.is_available()

    def get_status(self, symbol: str) -> dict:
        """Get circuit breaker status for symbol.

        Args:
            symbol: Trading symbol.

        Returns:
            Status dictionary.
        """
        breaker = self.get_or_create(symbol)
        return {
            "symbol": symbol,
            "state": breaker.state.value,
            "failure_count": breaker.failure_count,
            "opened_at": breaker.opened_at,
            "reason": breaker.reason,
        }

    def get_all_status(self) -> list:
        """Get status for all circuit breakers.

        Returns:
            List of status dictionaries.
        """
        return [self.get_status(symbol) for symbol in self.breakers]

    def reset_all(self) -> None:
        """Reset all circuit breakers."""
        for breaker in self.breakers.values():
            breaker._close()
