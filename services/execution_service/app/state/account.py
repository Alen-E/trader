"""Account state management."""

from dataclasses import dataclass, field
from typing import Dict
from datetime import datetime

from app.core.enums import PositionSide


@dataclass
class Account:
    """Account state."""

    balance: float
    equity: float
    used_margin: float
    timestamp: datetime = field(default_factory=datetime.utcnow)

    @property
    def free_margin(self) -> float:
        """Calculate free margin."""
        return self.equity - self.used_margin

    def deposit(self, amount: float) -> None:
        """Deposit funds.

        Args:
            amount: Amount to deposit
        """
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self.balance += amount
        self.equity += amount
        self.timestamp = datetime.utcnow()

    def withdraw(self, amount: float) -> None:
        """Withdraw funds.

        Args:
            amount: Amount to withdraw

        Raises:
            ValueError: If insufficient balance
        """
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if self.balance < amount:
            raise ValueError("Insufficient balance")
        self.balance -= amount
        self.equity -= amount
        self.timestamp = datetime.utcnow()

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "balance": self.balance,
            "equity": self.equity,
            "used_margin": self.used_margin,
            "free_margin": self.free_margin,
            "timestamp": self.timestamp.isoformat(),
        }
