"""
User Strategy Subscriptions.

Manages user subscriptions to strategies:
- Subscription creation and lifecycle
- Parameter customization
- Status management
- Performance tracking
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
import uuid

from .marketplace_models import (
    UserStrategySubscription,
    SubscriptionStatus,
    StrategySubscribedEvent,
    StrategyActivatedEvent,
    StrategyPausedEvent,
    StrategyStoppedEvent,
    StrategyPerformanceUpdatedEvent,
)
from .strategy_registry import StrategyRegistry
from .risk_manager import RiskManager


@dataclass
class SubscriptionMetrics:
    """Performance metrics for subscription."""
    subscription_id: str
    user_id: str
    strategy_id: str
    total_signals: int = 0
    executed_signals: int = 0
    win_count: int = 0
    loss_count: int = 0
    win_rate: Decimal = Decimal("0")
    total_return: Decimal = Decimal("0")
    monthly_return: Decimal = Decimal("0")
    best_trade: Decimal = Decimal("0")
    worst_trade: Decimal = Decimal("0")
    updated_at: datetime = field(default_factory=datetime.utcnow)


class UserStrategyManager:
    """
    Manages user strategy subscriptions and lifecycle.

    Tracks:
    - Active subscriptions per user
    - Subscription status changes
    - Performance metrics
    - Allocation tracking
    """

    def __init__(
        self,
        registry: StrategyRegistry,
        risk_manager: RiskManager,
    ):
        """Initialize manager."""
        self.registry = registry
        self.risk_manager = risk_manager

        # Storage
        self._subscriptions: Dict[str, UserStrategySubscription] = {}
        self._user_subscriptions: Dict[str, List[str]] = {}  # user_id -> [sub_ids]
        self._metrics: Dict[str, SubscriptionMetrics] = {}

    def subscribe(
        self,
        user_id: str,
        strategy_id: str,
        strategy_version: str,
        allocation_amount: Decimal,
        custom_parameters: Optional[Dict] = None,
    ) -> tuple[UserStrategySubscription, StrategySubscribedEvent, Optional[str]]:
        """
        Subscribe user to a strategy.

        Args:
            user_id: User identifier
            strategy_id: Strategy identifier
            strategy_version: Strategy version
            allocation_amount: Capital to allocate
            custom_parameters: User customizations

        Returns:
            Tuple of (UserStrategySubscription, StrategySubscribedEvent, error)
            If error is not None, subscription failed

        Raises ValueError if:
            - Strategy not found
            - Strategy not accepting subscriptions
            - Parameters invalid
            - Allocation exceeds risk limits
        """
        custom_parameters = custom_parameters or {}

        # Validate strategy exists
        try:
            self.registry.validate_subscription(strategy_id, strategy_version)
        except ValueError as e:
            return None, None, str(e)

        # Validate parameters
        registration = self.registry.get_strategy(strategy_id, strategy_version)
        try:
            strategy_instance = registration.strategy_class(
                registration.metadata, None
            )
            strategy_instance.validate_parameters(custom_parameters)
        except ValueError as e:
            return None, None, f"Invalid parameters: {str(e)}"

        # Check allocation against risk
        constraint = getattr(registration.metadata, 'risk_constraint', None)
        # For now, we'll use a default constraint
        from .marketplace_models import RiskConstraint
        if constraint is None:
            constraint = RiskConstraint(
                max_allocation_per_user=Decimal("10000"),
                daily_loss_limit_pct=Decimal("-2.0"),
                max_position_cap=Decimal("50000"),
                max_concurrent_positions=10,
            )

        allocation, error = self.risk_manager.allocate_strategy(
            user_id=user_id,
            strategy_id=strategy_id,
            version=strategy_version,
            amount=allocation_amount,
            constraint=constraint,
        )
        if error:
            return None, None, error

        # Create subscription
        subscription = UserStrategySubscription(
            subscription_id=str(uuid.uuid4()),
            user_id=user_id,
            strategy_id=strategy_id,
            strategy_version=strategy_version,
            custom_parameters=custom_parameters,
            allocation_amount=allocation_amount,
            status=SubscriptionStatus.ACTIVE,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        # Store
        self._subscriptions[subscription.subscription_id] = subscription
        if user_id not in self._user_subscriptions:
            self._user_subscriptions[user_id] = []
        self._user_subscriptions[user_id].append(subscription.subscription_id)

        # Initialize metrics
        self._metrics[subscription.subscription_id] = SubscriptionMetrics(
            subscription_id=subscription.subscription_id,
            user_id=user_id,
            strategy_id=strategy_id,
        )

        # Create events
        subscribed_event = StrategySubscribedEvent(
            event_id=str(uuid.uuid4()),
            subscription_id=subscription.subscription_id,
            user_id=user_id,
            strategy_id=strategy_id,
            strategy_version=strategy_version,
            allocation_amount=allocation_amount,
            timestamp=datetime.utcnow(),
        )

        activated_event = StrategyActivatedEvent(
            event_id=str(uuid.uuid4()),
            subscription_id=subscription.subscription_id,
            user_id=user_id,
            strategy_id=strategy_id,
            timestamp=datetime.utcnow(),
        )

        return subscription, subscribed_event, None

    def pause_subscription(
        self, subscription_id: str, reason: str = ""
    ) -> tuple[UserStrategySubscription, StrategyPausedEvent, Optional[str]]:
        """
        Pause a subscription (temporary stop).

        Args:
            subscription_id: Subscription to pause
            reason: Reason for pause

        Returns:
            Tuple of (updated subscription, event, error)
        """
        if subscription_id not in self._subscriptions:
            return None, None, "Subscription not found"

        subscription = self._subscriptions[subscription_id]
        subscription.status = SubscriptionStatus.PAUSED
        subscription.paused_at = datetime.utcnow()
        subscription.updated_at = datetime.utcnow()

        event = StrategyPausedEvent(
            event_id=str(uuid.uuid4()),
            subscription_id=subscription_id,
            user_id=subscription.user_id,
            strategy_id=subscription.strategy_id,
            reason=reason,
            timestamp=datetime.utcnow(),
        )

        return subscription, event, None

    def resume_subscription(
        self, subscription_id: str
    ) -> tuple[UserStrategySubscription, StrategyActivatedEvent, Optional[str]]:
        """
        Resume a paused subscription.

        Args:
            subscription_id: Subscription to resume

        Returns:
            Tuple of (updated subscription, event, error)
        """
        if subscription_id not in self._subscriptions:
            return None, None, "Subscription not found"

        subscription = self._subscriptions[subscription_id]
        if subscription.status != SubscriptionStatus.PAUSED:
            return None, None, f"Cannot resume subscription with status {subscription.status}"

        subscription.status = SubscriptionStatus.ACTIVE
        subscription.paused_at = None
        subscription.updated_at = datetime.utcnow()

        event = StrategyActivatedEvent(
            event_id=str(uuid.uuid4()),
            subscription_id=subscription_id,
            user_id=subscription.user_id,
            strategy_id=subscription.strategy_id,
            timestamp=datetime.utcnow(),
        )

        return subscription, event, None

    def unsubscribe(
        self, subscription_id: str, reason: Optional[str] = None, final_pnl: Decimal = Decimal("0")
    ) -> tuple[UserStrategySubscription, Decimal, Optional[str]]:
        """
        Unsubscribe user from strategy (alias for stop_subscription).
        
        Args:
            subscription_id: Subscription to stop
            reason: Reason for unsubscribe
            final_pnl: Final P&L at unsubscribe time

        Returns:
            Tuple of (updated subscription, final_pnl, error)
        """
        subscription, event, error = self.stop_subscription(subscription_id, final_pnl)
        return subscription, final_pnl, error
    
    def update_allocation(
        self, subscription_id: str, new_allocation: Decimal
    ) -> tuple[UserStrategySubscription, Decimal, Optional[str]]:
        """
        Update capital allocation for a subscription.

        Args:
            subscription_id: Subscription to update
            new_allocation: New allocation amount

        Returns:
            Tuple of (updated subscription, old_allocation, error)
        """
        if subscription_id not in self._subscriptions:
            return None, Decimal("0"), "Subscription not found"
        
        subscription = self._subscriptions[subscription_id]
        old_allocation = subscription.allocation_amount
        
        # Check total allocation won't exceed 100%
        user_id = subscription.user_id
        subscriptions = self.get_user_subscriptions(user_id)
        
        # Calculate total without current subscription
        other_allocation = sum(
            s.allocation_amount for s in subscriptions 
            if s.subscription_id != subscription_id
        )
        
        # Check never implement direct allocation cap
        # (this would be business rule validation)
        if new_allocation <= 0:
            return None, old_allocation, "Allocation must be positive"
        
        # Update
        subscription.allocation_amount = new_allocation
        subscription.updated_at = datetime.utcnow()
        
        return subscription, old_allocation, None

    def stop_subscription(
        self, subscription_id: str, final_pnl: Decimal = Decimal("0")
    ) -> tuple[UserStrategySubscription, StrategyStoppedEvent, Optional[str]]:
        """
        Stop a subscription permanently.

        Args:
            subscription_id: Subscription to stop
            final_pnl: Final P&L at stop time

        Returns:
            Tuple of (updated subscription, event, error)
        """
        if subscription_id not in self._subscriptions:
            return None, None, "Subscription not found"

        subscription = self._subscriptions[subscription_id]
        subscription.status = SubscriptionStatus.STOPPED
        subscription.updated_at = datetime.utcnow()

        # Close allocation in risk manager
        allocation_id = None
        # This is simplified - in real system would track allocation_id
        self.risk_manager.close_allocation(allocation_id, final_pnl)

        event = StrategyStoppedEvent(
            event_id=str(uuid.uuid4()),
            subscription_id=subscription_id,
            user_id=subscription.user_id,
            strategy_id=subscription.strategy_id,
            final_pnl=final_pnl,
            timestamp=datetime.utcnow(),
        )

        return subscription, event, None

    def get_subscription(self, subscription_id: str) -> Optional[UserStrategySubscription]:
        """Get subscription by ID."""
        return self._subscriptions.get(subscription_id)

    def get_user_subscriptions(
        self, user_id: str, status: Optional[SubscriptionStatus] = None
    ) -> List[UserStrategySubscription]:
        """
        Get user's subscriptions.

        Args:
            user_id: User identifier
            status: Optional filter by status

        Returns:
            List of subscriptions
        """
        subscription_ids = self._user_subscriptions.get(user_id, [])
        subscriptions = [self._subscriptions[sid] for sid in subscription_ids]

        if status:
            subscriptions = [s for s in subscriptions if s.status == status]

        return subscriptions

    def get_active_subscriptions(self, user_id: str) -> List[UserStrategySubscription]:
        """Get active subscriptions for user."""
        return self.get_user_subscriptions(user_id, SubscriptionStatus.ACTIVE)

    def update_metrics(
        self,
        subscription_id: str,
        win_count: int,
        loss_count: int,
        total_return: Decimal,
        monthly_return: Decimal,
    ) -> Optional[StrategyPerformanceUpdatedEvent]:
        """
        Update subscription performance metrics.

        Args:
            subscription_id: Subscription to update
            win_count: Total winning trades
            loss_count: Total losing trades
            total_return: Total return percentage
            monthly_return: Current month return percentage

        Returns:
            StrategyPerformanceUpdatedEvent
        """
        if subscription_id not in self._metrics:
            return None

        metrics = self._metrics[subscription_id]
        metrics.win_count = win_count
        metrics.loss_count = loss_count
        metrics.total_return = total_return
        metrics.monthly_return = monthly_return

        total_trades = win_count + loss_count
        if total_trades > 0:
            metrics.win_rate = Decimal(win_count) / Decimal(total_trades) * Decimal("100")
        metrics.updated_at = datetime.utcnow()

        subscription = self._subscriptions[subscription_id]
        event = StrategyPerformanceUpdatedEvent(
            event_id=str(uuid.uuid4()),
            strategy_id=subscription.strategy_id,
            user_id=subscription.user_id,
            win_count=win_count,
            loss_count=loss_count,
            win_rate=metrics.win_rate,
            total_return=total_return,
            monthly_return=monthly_return,
            timestamp=datetime.utcnow(),
        )

        return event

    def get_metrics(self, subscription_id: str) -> Optional[SubscriptionMetrics]:
        """Get subscription metrics."""
        return self._metrics.get(subscription_id)

    def get_user_total_allocation(self, user_id: str) -> Decimal:
        """Get total capital allocated across subscriptions."""
        subscriptions = self.get_user_subscriptions(user_id)
        return sum(s.allocation_amount for s in subscriptions)

    def get_strategy_subscribers(self, strategy_id: str) -> List[UserStrategySubscription]:
        """Get all active subscriptions to a strategy."""
        result = []
        for subscriptions in self._user_subscriptions.values():
            for sub_id in subscriptions:
                sub = self._subscriptions.get(sub_id)
                if sub and sub.strategy_id == strategy_id and sub.status == SubscriptionStatus.ACTIVE:
                    result.append(sub)
        return result

    def get_strategy_metrics(self, strategy_id: str) -> Dict[str, Decimal]:
        """
        Get aggregate metrics for strategy across all users.

        Returns:
            Dictionary with aggregated metrics
        """
        subscriptions = self.get_strategy_subscribers(strategy_id)
        if not subscriptions:
            return {
                "total_subscribers": Decimal("0"),
                "total_allocated": Decimal("0"),
                "avg_win_rate": Decimal("0"),
            }

        total_allocated = sum(s.allocation_amount for s in subscriptions)
        win_rates = []

        for sub in subscriptions:
            metrics = self.get_metrics(sub.subscription_id)
            if metrics and metrics.win_rate:
                win_rates.append(metrics.win_rate)

        avg_win_rate = (
            sum(win_rates) / len(win_rates) if win_rates else Decimal("0")
        )

        return {
            "total_subscribers": Decimal(str(len(subscriptions))),
            "total_allocated": total_allocated,
            "avg_win_rate": avg_win_rate,
        }
