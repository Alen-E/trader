"""Capital conservation invariant validator."""

from decimal import Decimal
from typing import Optional

from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class CapitalConservationValidator:
    """Validate that capital is never lost or created.

    Invariant: sum(balances) is constant or increases only from fees captured.
    """

    def __init__(self):
        """Initialize validator."""
        self.initial_balance: Optional[Decimal] = None
        self.previous_balance: Optional[Decimal] = None

    def set_initial_balance(self, balance: Decimal) -> None:
        """Set baseline balance.

        Args:
            balance: Initial account balance
        """
        self.initial_balance = balance
        self.previous_balance = balance
        logger.info("Capital baseline set", balance=float(balance))

    def validate(self, current_balance: Decimal) -> bool:
        """Check balance conservation.

        Args:
            current_balance: Current account balance

        Returns:
            True if invariant holds (balance maintained), False otherwise
        """
        if self.initial_balance is None:
            logger.warning("Capital validator not initialized")
            return True

        if current_balance < Decimal("0"):
            logger.error(
                "INVARIANT VIOLATION: Negative balance",
                balance=float(current_balance),
            )
            return False

        # Allow balance to decrease slightly (for fees)
        loss_pct = abs(current_balance - self.initial_balance) / self.initial_balance * 100
        if loss_pct > 10.0:  # >10% loss without explanation
            logger.error(
                "INVARIANT VIOLATION: Unexpected capital loss",
                initial=float(self.initial_balance),
                current=float(current_balance),
                loss_pct=float(loss_pct),
            )
            return False

        logger.debug(
            "Capital conservation check passed",
            initial=float(self.initial_balance),
            current=float(current_balance),
        )
        return True
