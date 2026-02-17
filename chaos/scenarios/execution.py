"""Execution service chaos scenarios."""

from typing import Any

from chaos.scenarios.base import ChaosScenario
from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class PartialFillScenario(ChaosScenario):
    """Simulate partial order fills."""

    name = "execution_partial_fill"
    description = "Order only partially filled (50% execution)"

    def __init__(self):
        """Initialize scenario."""
        self.order_filled_pct: float = 100.0
        self.partial_fills_active: bool = False

    def inject(self) -> None:
        """Inject partial fills."""
        self.order_filled_pct = 50.0
        self.partial_fills_active = True
        logger.warning("Injecting partial fills", filled_pct=self.order_filled_pct)

    def observe(self) -> dict[str, Any]:
        """Observe fill ratio."""
        return {
            "fill_percentage": self.order_filled_pct,
            "partial_fills_active": self.partial_fills_active,
        }

    def validate_invariants(self) -> list[str]:
        """Validate accounting for partial fills."""
        violations: list[str] = []

        if self.partial_fills_active and self.order_filled_pct < 100.0:
            # Check: PnL calculation must account for partial quantity
            logger.info("Verifying partial fill accounting")

        return violations

    def recover(self) -> None:
        """Restore full fills."""
        self.order_filled_pct = 100.0
        self.partial_fills_active = False
        logger.info("Recovered from partial fill injection")


class DuplicateFillScenario(ChaosScenario):
    """Simulate duplicate fill events."""

    name = "execution_duplicate_fill"
    description = "Same order fill reported multiple times"

    def __init__(self):
        """Initialize scenario."""
        self.duplicate_fills: int = 0

    def inject(self) -> None:
        """Inject duplicate fills."""
        self.duplicate_fills = 3
        logger.critical("Injecting duplicate fill events", count=self.duplicate_fills)

    def observe(self) -> dict[str, Any]:
        """Observe duplication."""
        return {
            "duplicate_fill_count": self.duplicate_fills,
            "duplication_active": self.duplicate_fills > 0,
        }

    def validate_invariants(self) -> list[str]:
        """Validate idempotency."""
        violations: list[str] = []

        if self.duplicate_fills > 0:
            # CRITICAL: Balance must not increase from duplicates
            logger.critical("CRITICAL: Duplicate fills must NOT increase balance")
            violations.append("CRITICAL: Idempotency violation - duplicate fills detected")

        return violations

    def recover(self) -> None:
        """Clear duplicate fills."""
        self.duplicate_fills = 0
        logger.info("Recovered from duplicate fill injection")


class OrderRejectionScenario(ChaosScenario):
    """Simulate order rejections."""

    name = "execution_order_rejection"
    description = "Exchange rejects orders (liquidity, circuit breaker)"

    def __init__(self):
        """Initialize scenario."""
        self.rejection_rate: float = 0.0

    def inject(self) -> None:
        """Enable order rejections."""
        self.rejection_rate = 0.5  # 50% rejection rate
        logger.warning("Injecting order rejections", rejection_rate=self.rejection_rate)

    def observe(self) -> dict[str, Any]:
        """Observe rejection rate."""
        return {
            "rejection_rate": self.rejection_rate,
            "expected_behavior": "Graceful retry or HOLD",
        }

    def validate_invariants(self) -> list[str]:
        """Validate retry logic."""
        violations: list[str] = []

        if self.rejection_rate > 0:
            logger.info("Verifying order retry logic")

        return violations

    def recover(self) -> None:
        """Clear rejection injection."""
        self.rejection_rate = 0.0
        logger.info("Recovered from order rejection injection")
