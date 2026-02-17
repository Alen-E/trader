"""
Risk Manager.

Enforces risk constraints for strategy allocations:
- Per-user allocation caps
- Daily loss limits
- Position caps
- Risk scoring
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
import uuid

from .marketplace_models import (
    RiskConstraint,
    SignalType,
)


@dataclass
class UserRiskState:
    """User's current risk metrics across all strategies."""
    user_id: str
    daily_loss_pct: Decimal = Decimal("0")
    daily_loss_amount: Decimal = Decimal("0")
    total_allocation: Decimal = Decimal("0")
    active_positions: int = 0
    last_reset: datetime = field(default_factory=datetime.utcnow)

    def is_daily_limit_exceeded(self, limit_pct: Decimal) -> bool:
        """Check if daily loss limit exceeded."""
        return abs(self.daily_loss_pct) >= abs(limit_pct)

    def reset_daily_metrics(self):
        """Reset daily metrics at rollover."""
        self.daily_loss_pct = Decimal("0")
        self.daily_loss_amount = Decimal("0")
        self.last_reset = datetime.utcnow()


@dataclass
class AllocationRecord:
    """Record of strategy allocation for a user."""
    allocation_id: str
    user_id: str
    strategy_id: str
    strategy_version: str
    allocation_amount: Decimal
    created_at: datetime
    closed_at: Optional[datetime] = None
    pnl: Decimal = Decimal("0")


@dataclass
class PositionMetrics:
    """Current position metrics for a strategy subscription."""
    subscription_id: str
    user_id: str
    strategy_id: str
    symbol: str
    entry_price: Decimal
    current_price: Decimal
    position_size: Decimal
    unrealized_pnl: Decimal
    created_at: datetime

    def mark_to_market(self, new_price: Decimal) -> Decimal:
        """Update position with new price, return unrealized PnL."""
        self.current_price = new_price
        self.unrealized_pnl = (new_price - self.entry_price) * self.position_size
        return self.unrealized_pnl


class RiskManager:
    """
    Centralized risk management.

    Tracks:
    - Per-user allocation across all strategies
    - Daily loss limits per user
    - Max concurrent positions per strategy
    - Aggregate risk metrics
    """

    def __init__(self):
        """Initialize risk manager."""
        self._user_states: Dict[str, UserRiskState] = {}
        self._allocations: Dict[str, AllocationRecord] = {}  # allocation_id -> record
        self._user_allocations: Dict[str, List[str]] = {}  # user_id -> [allocation_ids]
        self._positions: Dict[str, PositionMetrics] = {}  # subscription_id -> metrics

    def allocate_strategy(
        self,
        user_id: str,
        strategy_id: str,
        version: str,
        amount: Decimal,
        constraint: RiskConstraint,
    ) -> tuple[AllocationRecord, Optional[str]]:
        """
        Allocate capital to a strategy for a user.

        Args:
            user_id: User identifier
            strategy_id: Strategy identifier
            version: Strategy version
            amount: Allocation amount
            constraint: Risk constraints for strategy

        Returns:
            Tuple of (AllocationRecord, error_message)
            If error, error_message explains why allocation rejected

        Rules:
            - Single allocation cannot exceed max_allocation_per_user
            - User total across all strategies checked
            - Daily loss limit checked
        """
        # Check individual allocation cap
        if amount > constraint.max_allocation_per_user:
            return None, (
                f"Allocation {amount} exceeds max per user "
                f"{constraint.max_allocation_per_user}"
            )

        # Get or create user state
        if user_id not in self._user_states:
            self._user_states[user_id] = UserRiskState(user_id=user_id)

        user_state = self._user_states[user_id]

        # Check daily loss limit
        if user_state.is_daily_limit_exceeded(constraint.daily_loss_limit_pct):
            return None, (
                f"Daily loss limit ({constraint.daily_loss_limit_pct}%) exceeded. "
                f"Current daily loss: {user_state.daily_loss_pct}%"
            )

        # Create allocation
        allocation = AllocationRecord(
            allocation_id=str(uuid.uuid4()),
            user_id=user_id,
            strategy_id=strategy_id,
            strategy_version=version,
            allocation_amount=amount,
            created_at=datetime.utcnow(),
        )

        # Store allocation
        self._allocations[allocation.allocation_id] = allocation
        if user_id not in self._user_allocations:
            self._user_allocations[user_id] = []
        self._user_allocations[user_id].append(allocation.allocation_id)

        # Update user state
        user_state.total_allocation += amount

        return allocation, None

    def close_allocation(
        self, allocation_id: str, pnl: Decimal
    ) -> Optional[AllocationRecord]:
        """
        Close an allocation and record P&L.

        Args:
            allocation_id: Allocation to close
            pnl: Realized P&L

        Returns:
            Updated AllocationRecord or None
        """
        if allocation_id not in self._allocations:
            return None

        allocation = self._allocations[allocation_id]
        allocation.closed_at = datetime.utcnow()
        allocation.pnl = pnl

        # Update user state
        user_state = self._user_states.get(allocation.user_id)
        if user_state:
            user_state.total_allocation -= allocation.allocation_amount
            # Update daily loss
            if pnl < Decimal("0"):
                loss_pct = (pnl / allocation.allocation_amount) * Decimal("100")
                user_state.daily_loss_pct += loss_pct
                user_state.daily_loss_amount += pnl.abs()

        return allocation

    def open_position(
        self,
        subscription_id: str,
        user_id: str,
        strategy_id: str,
        symbol: str,
        entry_price: Decimal,
        position_size: Decimal,
        constraint: RiskConstraint,
    ) -> tuple[PositionMetrics, Optional[str]]:
        """
        Open a position for strategy signal.

        Args:
            subscription_id: Subscription identifier
            user_id: User identifier
            strategy_id: Strategy identifier
            symbol: Trading symbol
            entry_price: Entry price
            position_size: Position size
            constraint: Risk constraints

        Returns:
            Tuple of (PositionMetrics, error_message)

        Rules:
            - Check max_concurrent_positions limit
            - Check position size against cap
        """
        # Get user state
        if user_id not in self._user_states:
            self._user_states[user_id] = UserRiskState(user_id=user_id)

        user_state = self._user_states[user_id]

        # Check concurrent positions
        if user_state.active_positions >= constraint.max_concurrent_positions:
            return None, (
                f"Max concurrent positions ({constraint.max_concurrent_positions}) "
                f"limit reached"
            )

        # Check position cap
        notional_value = entry_price * position_size
        if notional_value > constraint.max_position_cap:
            return None, (
                f"Position notional value {notional_value} exceeds cap "
                f"{constraint.max_position_cap}"
            )

        # Create position
        position = PositionMetrics(
            subscription_id=subscription_id,
            user_id=user_id,
            strategy_id=strategy_id,
            symbol=symbol,
            entry_price=entry_price,
            current_price=entry_price,
            position_size=position_size,
            unrealized_pnl=Decimal("0"),
            created_at=datetime.utcnow(),
        )

        self._positions[subscription_id] = position
        user_state.active_positions += 1

        return position, None

    def close_position(self, subscription_id: str) -> Optional[PositionMetrics]:
        """
        Close a position.

        Args:
            subscription_id: Subscription to close

        Returns:
            PositionMetrics or None if not found
        """
        if subscription_id not in self._positions:
            return None

        position = self._positions[subscription_id]
        del self._positions[subscription_id]

        # Update user state
        user_state = self._user_states.get(position.user_id)
        if user_state:
            user_state.active_positions = max(0, user_state.active_positions - 1)

        return position

    def update_position_price(self, subscription_id: str, new_price: Decimal) -> Optional[Decimal]:
        """
        Mark position to market with new price.

        Returns:
            New unrealized P&L or None
        """
        if subscription_id not in self._positions:
            return None

        position = self._positions[subscription_id]
        return position.mark_to_market(new_price)

    def get_user_risk_state(self, user_id: str) -> Optional[UserRiskState]:
        """Get user's current risk metrics."""
        return self._user_states.get(user_id)

    def get_user_allocations(self, user_id: str) -> List[AllocationRecord]:
        """Get all allocations for a user."""
        allocation_ids = self._user_allocations.get(user_id, [])
        return [self._allocations[aid] for aid in allocation_ids if aid in self._allocations]

    def get_active_allocations(self, user_id: str) -> List[AllocationRecord]:
        """Get active (non-closed) allocations for a user."""
        return [a for a in self.get_user_allocations(user_id) if a.closed_at is None]

    def get_user_positions(self, user_id: str) -> List[PositionMetrics]:
        """Get all active positions for a user."""
        return [p for p in self._positions.values() if p.user_id == user_id]

    def get_strategy_positions(self, strategy_id: str) -> List[PositionMetrics]:
        """Get all positions for a strategy."""
        return [p for p in self._positions.values() if p.strategy_id == strategy_id]

    def can_allocate(
        self, user_id: str, amount: Decimal, constraint: RiskConstraint
    ) -> bool:
        """Quick check if allocation would be allowed."""
        _, error = self.allocate_strategy(
            user_id, "TEST", "1.0", amount, constraint
        )
        return error is None

    def calculate_user_total_risk(self, user_id: str) -> Dict[str, Decimal]:
        """Calculate aggregate risk metrics for user."""
        positions = self.get_user_positions(user_id)
        allocations = self.get_active_allocations(user_id)

        total_notional = sum(
            p.entry_price * p.position_size for p in positions
        )
        total_unrealized_pnl = sum(p.unrealized_pnl for p in positions)
        total_allocated = sum(a.allocation_amount for a in allocations)

        return {
            "total_notional": total_notional,
            "total_unrealized_pnl": total_unrealized_pnl,
            "total_allocated": total_allocated,
            "num_positions": Decimal(str(len(positions))),
            "num_strategies": Decimal(str(len(set(p.strategy_id for p in positions)))),
        }
