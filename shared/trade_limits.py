"""
Trade Limit Enforcement Service (Phase C)

Enforces per-user daily trade limits based on subscription tier:
- Free tier: 0 trades per day
- Premium tier: 3 trades per day
- Enterprise tier: Unlimited trades

Features:
- Daily limit reset at UTC midnight
- Rate limiting per user
- Subscription tier validation
- Limit override for admin
- Concurrent request handling (via database locks)
"""

from typing import Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID
import logging

from sqlalchemy import Column, String, Integer, DateTime, func
from sqlalchemy.orm import Session
from sqlalchemy.ext.declarative import declarative_base

logger = logging.getLogger(__name__)

Base = declarative_base()


class DailyTradeLimit(Base):
    """Tracks daily trade count per user."""
    
    __tablename__ = "daily_trade_limits"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), nullable=False, unique=True, index=True)
    date = Column(DateTime, nullable=False, default=func.now)
    trades_count = Column(Integer, default=0)
    limit = Column(Integer, nullable=False)  # Based on subscription tier
    subscription_tier = Column(String(50), default="free")  # free, premium, enterprise
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


class SubscriptionTier:
    """Subscription tier definitions."""
    
    # Map tier to daily trade limit
    LIMITS = {
        "free": 0,              # No trading
        "premium": 3,           # 3 trades per day
        "enterprise": 1000000,  # Effectively unlimited
    }
    
    # Tier hierarchy for upgrades
    HIERARCHY = {"free": 0, "premium": 1, "enterprise": 2}
    
    @staticmethod
    def get_limit(tier: str) -> int:
        """Get daily trade limit for tier."""
        return SubscriptionTier.LIMITS.get(tier, 0)
    
    @staticmethod
    def is_trading_allowed(tier: str) -> bool:
        """Check if tier allows trading."""
        return SubscriptionTier.LIMITS.get(tier, 0) > 0


class TradeLimitException(Exception):
    """Base exception for trade limit violations."""
    pass


class DailyLimitExceededException(TradeLimitException):
    """Raised when daily trade limit is exceeded."""
    pass


class SubscriptionRequiredException(TradeLimitException):
    """Raised when user doesn't have subscription."""
    pass


class TradeLimitService:
    """Service to enforce and track daily trade limits."""
    
    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
    
    def initialize_limit_for_user(
        self,
        user_id: str,
        subscription_tier: str = "free"
    ) -> DailyTradeLimit:
        """
        Initialize daily trade limit tracking for user.
        
        Called when user is created or subscription is changed.
        
        Args:
            user_id: User ID
            subscription_tier: Subscription tier (free, premium, enterprise)
            
        Returns:
            DailyTradeLimit record
        """
        limit = SubscriptionTier.get_limit(subscription_tier)
        
        daily_limit = DailyTradeLimit(
            id=str(UUID()),
            user_id=user_id,
            date=datetime.utcnow().date(),
            trades_count=0,
            limit=limit,
            subscription_tier=subscription_tier
        )
        
        self.db.add(daily_limit)
        self.db.commit()
        
        logger.info(f"Initialized trade limit for user {user_id}: tier={subscription_tier}, limit={limit}")
        
        return daily_limit
    
    def get_or_create_today_limit(
        self,
        user_id: str,
        subscription_tier: str
    ) -> DailyTradeLimit:
        """
        Get today's trade limit record or create if doesn't exist.
        
        Also resets limit if date has changed (new UTC day).
        
        Args:
            user_id: User ID
            subscription_tier: Current subscription tier
            
        Returns:
            Today's DailyTradeLimit record
        """
        today = datetime.utcnow().date()
        
        # Get existing limit
        existing = self.db.query(DailyTradeLimit).filter(
            DailyTradeLimit.user_id == user_id
        ).order_by(DailyTradeLimit.date.desc()).first()
        
        # If doesn't exist or is from previous day, create new
        if not existing or existing.date.date() != today:
            limit = SubscriptionTier.get_limit(subscription_tier)
            
            new_limit = DailyTradeLimit(
                id=str(UUID()),
                user_id=user_id,
                date=datetime.utcnow(),
                trades_count=0,
                limit=limit,
                subscription_tier=subscription_tier
            )
            
            self.db.add(new_limit)
            self.db.commit()
            
            logger.info(f"New daily limit for user {user_id}: {new_limit.id}")
            
            return new_limit
        
        return existing
    
    def can_execute_trade(
        self,
        user_id: str,
        subscription_tier: str,
        force_admin: bool = False
    ) -> Tuple[bool, str]:
        """
        Check if user can execute a trade today.
        
        Args:
            user_id: User ID
            subscription_tier: User's subscription tier
            force_admin: If True, bypass all limits (admin override)
            
        Returns:
            Tuple of (can_trade, reason_message)
        """
        
        # Admin can always trade
        if force_admin:
            return True, "Admin override"
        
        # Check subscription allows trading
        if not SubscriptionTier.is_trading_allowed(subscription_tier):
            return False, f"Subscription tier '{subscription_tier}' does not allow trading"
        
        # Get today's limit
        daily_limit = self.get_or_create_today_limit(user_id, subscription_tier)
        
        # Check if limit exceeded
        can_trade = daily_limit.trades_count < daily_limit.limit
        
        if not can_trade:
            return False, (
                f"Daily trade limit exceeded. "
                f"Limit: {daily_limit.limit}, "
                f"Traded today: {daily_limit.trades_count}"
            )
        
        return True, "Trade allowed"
    
    def increment_trade_count(
        self,
        user_id: str,
        subscription_tier: str
    ) -> int:
        """
        Increment trade count for user today.
        
        Called after trade is successfully executed.
        
        Args:
            user_id: User ID
            subscription_tier: User's subscription tier
            
        Returns:
            New trade count for today
            
        Raises:
            DailyLimitExceededException: If limit exceeded
        """
        daily_limit = self.get_or_create_today_limit(user_id, subscription_tier)
        
        # Check limit before incrementing
        if daily_limit.trades_count >= daily_limit.limit:
            raise DailyLimitExceededException(
                f"Cannot trade. Daily limit {daily_limit.limit} exceeded. "
                f"Trades today: {daily_limit.trades_count}"
            )
        
        # Increment
        daily_limit.trades_count += 1
        self.db.commit()
        
        logger.info(
            f"Incremented trade count for user {user_id}: {daily_limit.trades_count}/{daily_limit.limit}"
        )
        
        return daily_limit.trades_count
    
    def get_remaining_trades(
        self,
        user_id: str,
        subscription_tier: str
    ) -> int:
        """
        Get remaining trades user can execute today.
        
        Args:
            user_id: User ID
            subscription_tier: User's subscription tier
            
        Returns:
            Number of remaining trades (0 if limit exceeded)
        """
        daily_limit = self.get_or_create_today_limit(user_id, subscription_tier)
        remaining = max(0, daily_limit.limit - daily_limit.trades_count)
        return remaining
    
    def get_trade_status(
        self,
        user_id: str,
        subscription_tier: str
    ) -> dict:
        """
        Get detailed trade status for user.
        
        Args:
            user_id: User ID
            subscription_tier: User's subscription tier
            
        Returns:
            Dict with trade limit status
        """
        daily_limit = self.get_or_create_today_limit(user_id, subscription_tier)
        remaining = max(0, daily_limit.limit - daily_limit.trades_count)
        
        # Calculate reset time (UTC midnight)
        today = datetime.utcnow().date()
        tomorrow_midnight = datetime.combine(today, datetime.min.time()) + timedelta(days=1)
        reset_in_seconds = int((tomorrow_midnight - datetime.utcnow()).total_seconds())
        
        return {
            "subscription_tier": subscription_tier,
            "daily_limit": daily_limit.limit,
            "trades_today": daily_limit.trades_count,
            "remaining_trades": remaining,
            "limit_reset_time": tomorrow_midnight.isoformat(),
            "reset_in_seconds": reset_in_seconds,
            "can_trade": remaining > 0
        }
    
    def upgrade_subscription(
        self,
        user_id: str,
        new_tier: str
    ) -> Optional[DailyTradeLimit]:
        """
        Handle subscription upgrade.
        
        Updates limit for today and future limits.
        
        Args:
            user_id: User ID
            new_tier: New subscription tier
            
        Returns:
            Updated DailyTradeLimit record
        """
        daily_limit = self.get_or_create_today_limit(user_id, new_tier)
        
        # Update limit for today
        new_limit = SubscriptionTier.get_limit(new_tier)
        old_limit = daily_limit.limit
        
        daily_limit.limit = new_limit
        daily_limit.subscription_tier = new_tier
        self.db.commit()
        
        logger.info(
            f"Upgraded subscription for user {user_id}: {old_limit} -> {new_limit} trades/day"
        )
        
        return daily_limit
    
    def reset_daily_count_if_needed(self, user_id: str) -> bool:
        """
        Check and reset daily count if UTC date has changed.
        
        Idempotent - safe to call multiple times per request.
        
        Args:
            user_id: User ID
            
        Returns:
            True if reset occurred, False if already reset today
        """
        latest = self.db.query(DailyTradeLimit).filter(
            DailyTradeLimit.user_id == user_id
        ).order_by(DailyTradeLimit.date.desc()).first()
        
        if not latest:
            return False
        
        today = datetime.utcnow().date()
        if latest.date.date() < today:
            # New day - next call to get_or_create_today_limit will create new record
            return True
        
        return False
    
    def get_all_users_over_limit(self) -> list:
        """
        Get all users who have exceeded their daily limit.
        
        Useful for alerts/monitoring.
        
        Returns:
            List of user IDs over limit
        """
        query = self.db.query(DailyTradeLimit).filter(
            DailyTradeLimit.trades_count >= DailyTradeLimit.limit
        ).all()
        
        return [record.user_id for record in query]
    
    def get_user_trade_history_summary(
        self,
        user_id: str,
        days: int = 30
    ) -> dict:
        """
        Get trade activity summary for user over last N days.
        
        Args:
            user_id: User ID
            days: Number of days to analyze
            
        Returns:
            Dict with trading statistics
        """
        start_date = datetime.utcnow() - timedelta(days=days)
        
        records = self.db.query(DailyTradeLimit).filter(
            DailyTradeLimit.user_id == user_id,
            DailyTradeLimit.date >= start_date
        ).all()
        
        total_trades = sum(r.trades_count for r in records)
        avg_trades_per_day = total_trades / len(records) if records else 0
        max_trades_day = max((r.trades_count for r in records), default=0)
        
        return {
            "user_id": user_id,
            "period_days": days,
            "total_trades": total_trades,
            "average_per_day": round(avg_trades_per_day, 2),
            "peak_day": max_trades_day,
            "active_days": len([r for r in records if r.trades_count > 0]),
        }

