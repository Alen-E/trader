"""
Reward Schema - Return and reward metrics for reinforcement learning.
Defines reward signals and return calculations for AI/ML training.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any
from enum import Enum


class RewardType(str, Enum):
    """Types of reward signals."""
    SIMPLE_RETURN = "simple_return"
    LOG_RETURN = "log_return"
    SHARPE_ADJUSTED = "sharpe_adjusted"
    RISK_PARITY = "risk_parity"
    SORTINO_ADJUSTED = "sortino_adjusted"
    ALPHA_SIGNAL = "alpha_signal"
    CUSTOM = "custom"


@dataclass
class ReturnMetrics:
    """Return calculation and statistics."""
    
    # Simple returns
    period_return: float
    daily_return: float
    weekly_return: float
    monthly_return: float
    
    # Log returns
    log_return: float = field(init=False)
    
    # Cumulative returns
    cumulative_return: float = 0.0
    
    # Return adjustments
    excess_return: float = field(default=0.0)  # vs benchmark
    
    def __post_init__(self):
        """Calculate derived returns."""
        import math
        self.log_return = math.log(1 + self.period_return) if self.period_return > -1 else 0.0
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "period_return": self.period_return,
            "daily_return": self.daily_return,
            "weekly_return": self.weekly_return,
            "monthly_return": self.monthly_return,
            "log_return": self.log_return,
            "cumulative_return": self.cumulative_return,
            "excess_return": self.excess_return,
        }


@dataclass
class RiskAdjustedReturns:
    """Risk-adjusted return metrics."""
    
    # Risk-adjusted metrics
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    information_ratio: float
    treynor_ratio: float
    
    # Efficiency metrics
    return_over_volatility: float
    return_over_drawdown: float
    
    # Time-weighted returns
    time_weighted_return: float
    money_weighted_return: float
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "sharpe_ratio": self.sharpe_ratio,
            "sortino_ratio": self.sortino_ratio,
            "calmar_ratio": self.calmar_ratio,
            "information_ratio": self.information_ratio,
            "treynor_ratio": self.treynor_ratio,
            "return_over_volatility": self.return_over_volatility,
            "return_over_drawdown": self.return_over_drawdown,
            "time_weighted_return": self.time_weighted_return,
            "money_weighted_return": self.money_weighted_return,
        }


@dataclass
class RewardSignal:
    """Single reward signal for RL/ML training."""
    
    # Core reward
    reward_value: float
    reward_type: RewardType
    
    # Return metrics
    returns: ReturnMetrics
    risk_adjusted: RiskAdjustedReturns
    
    # Reward components
    return_component: float = 0.0  # Weight on returns
    risk_component: float = 0.0  # Weight on risk control
    execution_quality_component: float = 0.0  # Weight on execution
    
    # Normalized reward
    normalized_reward: float = field(init=False)
    reward_percentile: float = 50.0  # Position in reward distribution
    
    # Reward decay
    time_decay_factor: float = 1.0
    adjusted_reward: float = field(init=False)
    
    # Metadata
    episode_step: int = 0
    episode_return: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Calculate derived rewards."""
        # Normalize reward to [-1, 1] range
        import math
        self.normalized_reward = math.tanh(self.reward_value)
        
        # Apply time decay
        self.adjusted_reward = self.reward_value * self.time_decay_factor
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "reward_value": self.reward_value,
            "reward_type": self.reward_type.value,
            "returns": self.returns.to_dict(),
            "risk_adjusted": self.risk_adjusted.to_dict(),
            "return_component": self.return_component,
            "risk_component": self.risk_component,
            "execution_quality_component": self.execution_quality_component,
            "normalized_reward": self.normalized_reward,
            "reward_percentile": self.reward_percentile,
            "time_decay_factor": self.time_decay_factor,
            "adjusted_reward": self.adjusted_reward,
            "episode_step": self.episode_step,
            "episode_return": self.episode_return,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class EpisodeReward:
    """Cumulative reward for an entire episode/trading session."""
    
    episode_id: str
    
    # Episode metrics
    start_time: datetime
    end_time: datetime
    episode_duration: float  # Hours
    
    # Rewards
    total_reward: float
    average_reward: float
    max_reward: float
    min_reward: float
    
    # Return metrics
    episode_return: float
    episode_return_pct: float
    max_drawdown: float
    
    # Quality metrics
    win_rate: float  # Percentage of profitable trades
    profit_factor: float  # Gross profit / gross loss
    reward_consistency: float  # Std dev of rewards
    
    # AI/ML metrics for training
    exploration_rate: float  # Epsilon in epsilon-greedy
    learning_rate: float
    batch_size: int = 32
    
    # Reward components
    reward_components: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "episode_id": self.episode_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "episode_duration": self.episode_duration,
            "total_reward": self.total_reward,
            "average_reward": self.average_reward,
            "max_reward": self.max_reward,
            "min_reward": self.min_reward,
            "episode_return": self.episode_return,
            "episode_return_pct": self.episode_return_pct,
            "max_drawdown": self.max_drawdown,
            "win_rate": self.win_rate,
            "profit_factor": self.profit_factor,
            "reward_consistency": self.reward_consistency,
            "exploration_rate": self.exploration_rate,
            "learning_rate": self.learning_rate,
            "batch_size": self.batch_size,
            "reward_components": self.reward_components,
        }


# Standard reward calculation presets
REWARD_PRESETS = {
    "conservative": {
        "sharpe_weight": 0.4,
        "return_weight": 0.3,
        "drawdown_weight": 0.3,
    },
    "aggressive": {
        "sharpe_weight": 0.2,
        "return_weight": 0.7,
        "drawdown_weight": 0.1,
    },
    "balanced": {
        "sharpe_weight": 0.33,
        "return_weight": 0.33,
        "drawdown_weight": 0.34,
    },
}
