"""
Strategy Marketplace Models and Events.

All models are immutable for determinism and replay-safety.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID


class SignalType(str, Enum):
    """Signal types."""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class StrategyStatus(str, Enum):
    """Strategy lifecycle status."""
    REGISTERED = "REGISTERED"
    DEPRECATED = "DEPRECATED"
    DISCONTINUED = "DISCONTINUED"


class SubscriptionStatus(str, Enum):
    """User subscription status."""
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"


class SignalOrigin(str, Enum):
    """Origin of signal generation."""
    SCHEDULED = "SCHEDULED"
    MANUAL = "MANUAL"
    WEBHOOK = "WEBHOOK"


# ============================================================================
# CORE MODELS - STRATEGY DEFINITION
# ============================================================================

@dataclass(frozen=True)
class StrategyParameter:
    """Parameter definition for a strategy."""
    name: str
    parameter_type: str  # float, int, str, bool
    default_value: Any
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    description: str = ""


@dataclass(frozen=True)
class StrategyBase:
    """Base strategy metadata (immutable)."""
    strategy_id: str  # Unique identifier
    name: str
    version: str
    description: str = ""
    supported_symbols: tuple = ()  # BTC, ETH, SOL, etc.
    timeframe: str = "1h"  # 1m, 5m, 15m, 1h, 4h, 1d
    parameters_schema: tuple = ()  # Tuple of StrategyParameter
    risk_profile: str = "MEDIUM"  # LOW, MEDIUM, HIGH
    author: str = ""
    status: StrategyStatus = StrategyStatus.REGISTERED


@dataclass(frozen=True)
class RiskConstraint:
    """Risk constraint for strategy allocation."""
    max_allocation_per_user: Decimal  # Max amount user can allocate
    daily_loss_limit_pct: Decimal  # -2.0 = 2% max loss per day
    max_position_cap: Decimal  # Max notional value at any time
    max_concurrent_positions: int = 10


@dataclass(frozen=True)
class StrategyFeatures:
    """Market features passed to strategy."""
    symbol: str
    close: Decimal
    high: Decimal
    low: Decimal
    open_price: Decimal
    volume: Decimal
    timestamp: datetime
    ma_20: Optional[Decimal] = None
    ma_50: Optional[Decimal] = None
    rsi: Optional[Decimal] = None
    macd: Optional[Decimal] = None
    bollinger_upper: Optional[Decimal] = None
    bollinger_lower: Optional[Decimal] = None


@dataclass
class StrategyState:
    """Mutable state for strategy execution (snapshot)."""
    strategy_id: str
    user_id: str
    last_signal: Optional[SignalType] = None
    last_signal_timestamp: Optional[datetime] = None
    consecutive_losses: int = 0
    current_position_price: Optional[Decimal] = None
    daily_pnl: Decimal = Decimal("0")
    total_pnl: Decimal = Decimal("0")


# ============================================================================
# SUBSCRIPTION MODELS
# ============================================================================

@dataclass
class UserStrategySubscription:
    """User's subscription to a strategy."""
    subscription_id: str
    user_id: str
    strategy_id: str
    strategy_version: str
    custom_parameters: Dict[str, Any]  # User overrides
    allocation_amount: Decimal  # Amount allocated to this strategy
    status: SubscriptionStatus
    created_at: datetime
    updated_at: datetime
    paused_at: Optional[datetime] = None


# ============================================================================
# SIGNAL MODELS
# ============================================================================

@dataclass(frozen=True)
class StrategySignal:
    """Generated signal from strategy."""
    signal_id: str
    strategy_id: str
    user_id: str
    symbol: str
    signal_type: SignalType
    confidence: Decimal  # 0.0 to 1.0
    entry_price: Decimal
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    position_size: Decimal  # Recommended position size
    reason: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    candle_timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class DeterminismCheckRecord:
    """Record for determinism verification."""
    signal_id: str
    strategy_id: str
    user_id: str
    input_hash: str  # Hash of input features
    output_hash: str  # Hash of signal output
    execution_time_ms: int
    timestamp: datetime = field(default_factory=datetime.utcnow)


# ============================================================================
# EVENTS
# ============================================================================

@dataclass(frozen=True)
class StrategyRegisteredEvent:
    """Emitted when strategy is registered."""
    event_id: str
    strategy_id: str
    name: str
    version: str
    supported_symbols: tuple
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyDeprecatedEvent:
    """Emitted when strategy is deprecated."""
    event_id: str
    strategy_id: str
    reason: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategySubscribedEvent:
    """Emitted when user subscribes to strategy."""
    event_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    strategy_version: str
    allocation_amount: Decimal
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyActivatedEvent:
    """Emitted when subscription is activated."""
    event_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyPausedEvent:
    """Emitted when subscription is paused."""
    event_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    reason: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyStoppedEvent:
    """Emitted when subscription is stopped."""
    event_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    final_pnl: Decimal = Decimal("0")
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategySignalGeneratedEvent:
    """Emitted when strategy generates signal."""
    event_id: str
    signal_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    symbol: str
    signal_type: SignalType
    confidence: Decimal
    entry_price: Decimal
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    position_size: Decimal
    reason: str
    origin: SignalOrigin
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategySignalSkippedEvent:
    """Emitted when signal is skipped (e.g., cooldown, duplicate)."""
    event_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    symbol: str
    reason: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyPerformanceUpdatedEvent:
    """Emitted when performance metrics are updated."""
    event_id: str
    strategy_id: str
    user_id: str
    win_count: int
    loss_count: int
    win_rate: Decimal
    total_return: Decimal
    monthly_return: Decimal
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyVersionReleasedEvent:
    """Emitted when new version of strategy is released."""
    event_id: str
    strategy_id: str
    version: str
    previous_version: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyAIscoreUpdatedEvent:
    """Emitted when AI score is updated for a strategy."""
    event_id: str
    strategy_id: str
    ai_score: Decimal  # 0-100
    previous_score: Optional[Decimal] = None
    calculation_date: datetime = field(default_factory=datetime.utcnow)
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class StrategyUnsubscribedEvent:
    """Emitted when user unsubscribes from strategy."""
    event_id: str
    subscription_id: str
    user_id: str
    strategy_id: str
    final_pnl: Decimal = Decimal("0")
    timestamp: datetime = field(default_factory=datetime.utcnow)


# ============================================================================
# PERFORMANCE & SCORING MODELS
# ============================================================================

@dataclass(frozen=True)
class StrategyPerformanceSnapshot:
    """
    Immutable snapshot of strategy performance.
    Generated daily or per epoch for auditability and replay-safety.
    """
    snapshot_id: str
    strategy_id: str
    version: str
    snapshot_date: datetime  # Date of snapshot
    
    # Returns & PnL
    total_pnl: Decimal
    total_return_pct: Decimal
    
    # Risk Metrics
    sharpe_ratio: Decimal
    sortino_ratio: Decimal
    max_drawdown: Decimal
    volatility: Decimal
    
    # Trade Metrics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: Decimal
    
    # Fee Metrics
    fees_generated: Decimal
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class StrategyAIscoreCalculation:
    """Calculation details for AI score (mutable during calculation)."""
    strategy_id: str
    version: str
    
    # Input metrics
    risk_adjusted_return: Decimal  # Return / Volatility
    drawdown_stability: Decimal    # 1 - (max_drawdown / max_return)
    volatility_consistency: Decimal  # Inverse of volatility coefficient
    recent_decay_factor: Decimal     # More recent performance weighted higher
    
    # Output
    ai_score: Decimal  # 0-100 weighted average
    calculation_date: datetime
    
    def calculate_score(self) -> Decimal:
        """
        Calculate deterministic AI score.
        Formula:
        score = (40% * risk_adjusted) + (30% * drawdown_stability) + 
                (20% * volatility) + (10% * recent_decay)
        All normalized to 0-100 scale.
        """
        # Normalize inputs to 0-100
        risk_adj_norm = min(Decimal(100), self.risk_adjusted_return * Decimal(10))
        drawdown_norm = self.drawdown_stability * Decimal(100)
        volatility_norm = self.volatility_consistency * Decimal(100)
        decay_norm = self.recent_decay_factor * Decimal(100)
        
        # Weighted calculation
        score = (
            (risk_adj_norm * Decimal("0.40")) +
            (drawdown_norm * Decimal("0.30")) +
            (volatility_norm * Decimal("0.20")) +
            (decay_norm * Decimal("0.10"))
        )
        
        return min(Decimal(100), max(Decimal(0), score))


@dataclass(frozen=True)
class StrategyMarketplaceMetadata:
    """
    Extended metadata for strategy in marketplace.
    Includes deprecated/replacement tracking.
    """
    strategy_id: str
    version: str
    ai_score: Optional[Decimal]  # Latest AI score (0-100)
    is_deprecated: bool = False
    deprecation_reason: Optional[str] = None
    replacement_strategy_id: Optional[str] = None  # If deprecated, new strategy
    replacement_version: Optional[str] = None
    new_subscriptions_allowed: bool = True
    category: str = "ai_hybrid"  # trend, mean_reversion, breakout, ai_hybrid
    approval_status: str = "APPROVED"  # PENDING, APPROVED, REJECTED
    approved_at: Optional[datetime] = None
    last_performance_update: Optional[datetime] = None
    total_users: int = 0
    total_aum: Decimal = Decimal("0")  # Assets under management
