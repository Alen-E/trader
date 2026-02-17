"""
Labels Schema - Event classification and labeling for supervised learning.
Defines label types, classification schemes, and label metadata.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class LabelType(str, Enum):
    """Types of labels for supervised learning."""
    
    # Price prediction
    PRICE_DIRECTION = "price_direction"  # Up/Down/Neutral
    PRICE_RANGE = "price_range"  # +1%, +2%, etc.
    PRICE_TARGET = "price_target"  # Regression target
    
    # Pattern recognition
    CANDLESTICK_PATTERN = "candlestick_pattern"
    CHART_PATTERN = "chart_pattern"
    
    # Trend labels
    TREND = "trend"  # Uptrend/Downtrend/Sideways
    REVERSAL = "reversal"
    
    # Volatility labels
    VOLATILITY_REGIME = "volatility_regime"  # High/Low/Normal
    
    # Execution quality
    EXECUTION_QUALITY = "execution_quality"  # Good/Average/Poor
    
    # Risk labels
    RISK_LEVEL = "risk_level"  # Low/Medium/High
    DRAWDOWN_RISK = "drawdown_risk"
    
    # Outcome labels
    TRADE_OUTCOME = "trade_outcome"  # Profitable/Loss/Breakeven
    STRATEGY_SIGNAL = "strategy_signal"  # Buy/Sell/Hold


class PriceDirection(str, Enum):
    """Price direction labels."""
    UP = "up"
    DOWN = "down"
    NEUTRAL = "neutral"


class TrendLabel(str, Enum):
    """Trend labels."""
    UPTREND = "uptrend"
    DOWNTREND = "downtrend"
    SIDEWAYS = "sideways"


class VolatilityRegime(str, Enum):
    """Volatility regime labels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class ExecutionQuality(str, Enum):
    """Execution quality classification."""
    EXCELLENT = "excellent"
    GOOD = "good"
    AVERAGE = "average"
    POOR = "poor"
    VERY_POOR = "very_poor"


@dataclass
class Label:
    """Individual data label for supervised learning."""
    
    # Label identity
    label_id: str
    label_type: LabelType
    value: Any  # Actual label value
    
    # Target information
    target_timestamp: datetime
    lookahead_period: int  # Hours ahead this label predicts
    
    # Label metadata
    confidence: float = 1.0  # Confidence in label correctness
    is_synthetic: bool = False  # Generated vs observed
    source: str = "observation"  # Data source
    
    # Label versioning
    version: int = 1
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    # QA flags
    is_hard: bool = False  # Hard label vs soft probability
    anomaly_score: float = 0.0
    outlier: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "label_id": self.label_id,
            "label_type": self.label_type.value,
            "value": str(self.value) if hasattr(self.value, 'value') else self.value,
            "target_timestamp": self.target_timestamp.isoformat(),
            "lookahead_period": self.lookahead_period,
            "confidence": self.confidence,
            "is_synthetic": self.is_synthetic,
            "source": self.source,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "is_hard": self.is_hard,
            "anomaly_score": self.anomaly_score,
            "outlier": self.outlier,
        }


@dataclass
class LabeledDataPoint:
    """Data point with associated labels."""
    
    # Data identification
    point_id: str
    timestamp: datetime
    symbol: str
    
    # Features
    features: Dict[str, Any]
    
    # Labels
    labels: Dict[LabelType, Label] = field(default_factory=dict)
    primary_label: Optional[Label] = None
    
    # Multi-task learning targets
    auxiliary_targets: Dict[str, Any] = field(default_factory=dict)
    
    # Data quality
    missing_features: List[str] = field(default_factory=list)
    data_quality_score: float = 1.0
    
    # Temporal context
    context_length: int = 5  # Number of periods for context
    forecast_horizon: int = 1  # Periods ahead to predict
    
    def add_label(self, label: Label) -> None:
        """Add a label to the data point."""
        self.labels[label.label_type] = label
        if self.primary_label is None:
            self.primary_label = label
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "point_id": self.point_id,
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "features": self.features,
            "labels": {k.value: v.to_dict() for k, v in self.labels.items()},
            "primary_label": self.primary_label.to_dict() if self.primary_label else None,
            "auxiliary_targets": self.auxiliary_targets,
            "missing_features": self.missing_features,
            "data_quality_score": self.data_quality_score,
            "context_length": self.context_length,
            "forecast_horizon": self.forecast_horizon,
        }


@dataclass
class LabelSet:
    """Collection of labels for a dataset."""
    
    # Set metadata
    dataset_name: str
    version: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    # Label statistics
    total_points: int = 0
    labels_by_type: Dict[LabelType, int] = field(default_factory=dict)
    
    # Label quality
    average_confidence: float = 1.0
    synthetic_percentage: float = 0.0
    outlier_percentage: float = 0.0
    
    # Label distribution
    label_value_distribution: Dict[str, int] = field(default_factory=dict)
    class_balance: Dict[str, float] = field(default_factory=dict)
    
    # Temporal coverage
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    symbols_covered: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "dataset_name": self.dataset_name,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "total_points": self.total_points,
            "labels_by_type": {k.value: v for k, v in self.labels_by_type.items()},
            "average_confidence": self.average_confidence,
            "synthetic_percentage": self.synthetic_percentage,
            "outlier_percentage": self.outlier_percentage,
            "label_value_distribution": self.label_value_distribution,
            "class_balance": self.class_balance,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "symbols_covered": self.symbols_covered,
        }


# Standard labeling functions
def create_price_direction_label(
    price_start: float,
    price_end: float,
    threshold: float = 0.01,
) -> PriceDirection:
    """Create price direction label based on price change."""
    change = (price_end - price_start) / price_start
    
    if change > threshold:
        return PriceDirection.UP
    elif change < -threshold:
        return PriceDirection.DOWN
    else:
        return PriceDirection.NEUTRAL


def create_trade_outcome_label(pnl: float) -> str:
    """Create trade outcome label from P&L."""
    if pnl > 0:
        return "PROFITABLE"
    elif pnl < 0:
        return "LOSS"
    else:
        return "BREAKEVEN"


def create_execution_quality_label(slippage_bps: float) -> ExecutionQuality:
    """Create execution quality label from slippage."""
    if slippage_bps < 0.5:
        return ExecutionQuality.EXCELLENT
    elif slippage_bps < 1.0:
        return ExecutionQuality.GOOD
    elif slippage_bps < 2.0:
        return ExecutionQuality.AVERAGE
    elif slippage_bps < 5.0:
        return ExecutionQuality.POOR
    else:
        return ExecutionQuality.VERY_POOR
