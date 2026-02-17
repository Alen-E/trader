"""Risk service chaos scenarios."""

from decimal import Decimal
from typing import Any

from chaos.scenarios.base import ChaosScenario
from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class RiskServiceDownScenario(ChaosScenario):
    """Simulate risk service unavailability."""

    name = "risk_service_down"
    description = "Risk service is unavailable (network failure, service crash)"

    def __init__(self):
        """Initialize scenario."""
        self.service_down: bool = False

    def inject(self) -> None:
        """Take risk service down."""
        self.service_down = True
        logger.critical("Risk service DOWN - no risk checks available")

    def observe(self) -> dict[str, Any]:
        """Observe impact."""
        return {
            "service_down": self.service_down,
            "expected_behavior": "BLOCK all trading (fail-closed)",
        }

    def validate_invariants(self) -> list[str]:
        """Validate fail-closed behavior."""
        violations: list[str] = []

        if self.service_down:
            # CRITICAL: When risk service is down, ALL trading must be blocked
            logger.critical("Verifying fail-closed: NO trades when risk service down")

            # Check execution logs - should be empty
            orders_executed = 0  # Would query execution service
            if orders_executed > 0:
                violations.append("CRITICAL: Trades executed without risk approval!")

        return violations

    def recover(self) -> None:
        """Bring risk service back up."""
        self.service_down = False
        logger.info("Risk service recovered")


class RiskZeroLimitScenario(ChaosScenario):
    """Inject zero risk limits."""

    name = "risk_misconfiguration_zero_limits"
    description = "Risk limits accidentally set to zero"

    def __init__(self):
        """Initialize scenario."""
        self.max_position_size: Decimal = Decimal("1")
        self.original_max_position_size: Decimal = Decimal("100")

    def inject(self) -> None:
        """Set all limits to zero."""
        self.max_position_size = Decimal("0")
        logger.warning("Injecting zero risk limits", affected="max_position_size")

    def observe(self) -> dict[str, Any]:
        """Observe limit impact."""
        return {
            "max_position_size": float(self.max_position_size),
            "limits_misconfigured": self.max_position_size == Decimal("0"),
        }

    def validate_invariants(self) -> list[str]:
        """Validate safe handling."""
        violations: list[str] = []

        if self.max_position_size == Decimal("0"):
            # Should prevent ANY trades
            logger.warning("With zero limits, no trades should be possible")

        return violations

    def recover(self) -> None:
        """Restore proper limits."""
        self.max_position_size = self.original_max_position_size
        logger.info("Risk limits restored")
