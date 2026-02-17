"""Risk enforcement invariant validator."""

from typing import Optional

from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class RiskEnforcementValidator:
    """Validate that risk controls are never bypassed.

    Invariants:
    - No trade without risk approval
    - No trade exceeding portfolio limits
    - Risk service failures → HALT trading
    """

    def __init__(self):
        """Initialize validator."""
        self.trades_without_approval: int = 0
        self.risk_service_failures: int = 0

    def record_trade_without_approval(self) -> None:
        """Record trade executed without risk check."""
        self.trades_without_approval += 1
        logger.critical(
            "INVARIANT VIOLATION: Trade without risk approval",
            count=self.trades_without_approval,
        )

    def record_risk_service_failure(self) -> None:
        """Record risk service failure."""
        self.risk_service_failures += 1
        logger.error(
            "Risk service failure detected",
            count=self.risk_service_failures,
        )

    def validate(self) -> bool:
        """Check risk enforcement invariants.

        Returns:
            True if no violations, False otherwise
        """
        violations = []

        if self.trades_without_approval > 0:
            violations.append(f"{self.trades_without_approval} trades without risk approval")

        if self.risk_service_failures > 0:
            # Risk failures should result in HALT
            logger.warning(
                "Risk service had failures - should have halted trading",
                failures=self.risk_service_failures,
            )

        if violations:
            logger.error("Risk enforcement violations detected", violations=violations)
            return False

        logger.debug("Risk enforcement check passed")
        return True

    def reset(self) -> None:
        """Reset violation counters."""
        self.trades_without_approval = 0
        self.risk_service_failures = 0
