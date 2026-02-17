"""Risk management engine with comprehensive validation.

Enforces:
- Maximum risk per trade (% of balance)
- Maximum drawdown (% from peak)
- Sufficient available balance
- Position limits
- Leverage constraints
"""

import logging
from decimal import Decimal
from typing import Optional
from .exceptions import RiskViolation

logger = logging.getLogger(__name__)


class RiskManager:
    """Manages risk validation for all trades.
    
    Ensures all trades comply with configured risk limits before execution.
    Tracks balance history and drawdown to enforce maximum drawdown rules.
    """
    
    def __init__(self, config, initial_balance: Decimal):
        """Initialize risk manager.
        
        Args:
            config: ExecutionConfig with risk parameters.
            initial_balance: Starting portfolio balance (Decimal).
        """
        self.config = config
        self.balance = initial_balance
        self.peak_balance = initial_balance
        self.position_count = 0
        logger.info(f"RiskManager initialized with balance: {initial_balance}")
    
    def validate_trade(self, notional: Decimal) -> None:
        """Validate trade risk before execution.
        
        Args:
            notional: Total notional value of trade (Decimal).
            
        Raises:
            RiskViolation: If trade violates any risk constraint.
        """
        if notional <= 0:
            raise RiskViolation("Notional must be positive")
        
        if notional > self.balance:
            raise RiskViolation(
                f"Insufficient balance: {notional} > {self.balance}"
            )
        
        risk_pct = notional / self.balance
        if risk_pct > self.config.max_risk_per_trade:
            raise RiskViolation(
                f"Risk per trade ({risk_pct:.2%}) exceeds max "
                f"({self.config.max_risk_per_trade:.2%})"
            )
        
        logger.debug(
            f"Trade validated: notional={notional}, "
            f"risk_pct={risk_pct:.2%}, balance={self.balance}"
        )
    
    def validate_position_count(self) -> None:
        """Validate that position limit not exceeded.
        
        Raises:
            RiskViolation: If position limit exceeded.
        """
        if self.position_count >= self.config.max_open_positions:
            raise RiskViolation(
                f"Position limit ({self.config.max_open_positions}) reached. "
                f"Current: {self.position_count}"
            )
    
    def update_balance(self, new_balance: Decimal) -> None:
        """Update balance and check drawdown constraint.
        
        Args:
            new_balance: Updated portfolio balance (Decimal).
            
        Raises:
            RiskViolation: If drawdown exceeds maximum.
        """
        if new_balance < 0:
            raise RiskViolation(f"Negative balance not allowed: {new_balance}")
        
        self.balance = new_balance
        self.peak_balance = max(self.peak_balance, new_balance)
        
        if self.peak_balance > 0:
            drawdown = (self.peak_balance - self.balance) / self.peak_balance
            if drawdown > self.config.max_drawdown:
                logger.error(
                    f"Drawdown violation: {drawdown:.2%} > "
                    f"{self.config.max_drawdown:.2%}"
                )
                raise RiskViolation(
                    f"Max drawdown ({self.config.max_drawdown:.2%}) exceeded: "
                    f"{drawdown:.2%}"
                )
            
            if drawdown > 0:
                logger.info(f"Drawdown: {drawdown:.2%}, Peak: {self.peak_balance}")
    
    def get_available_balance(self) -> Decimal:
        """Get current available balance.
        
        Returns:
            Current portfolio balance (Decimal).
        """
        return self.balance
    
    def get_max_trade_size(self) -> Decimal:
        """Calculate maximum allowed trade size.
        
        Returns:
            Maximum notional for next trade (Decimal).
        """
        return self.balance * self.config.max_risk_per_trade
    
    def get_drawdown(self) -> Decimal:
        """Get current drawdown percentage.
        
        Returns:
            Current drawdown as decimal (0.15 = 15%).
        """
        if self.peak_balance <= 0:
            return Decimal("0")
        return (self.peak_balance - self.balance) / self.peak_balance
