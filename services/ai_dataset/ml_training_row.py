"""
ML Training Row Schema - Unified row for machine learning models.
Combines all features from market, position, risk, execution, rewards into single training sample.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional
import numpy as np


@dataclass
class MLTrainingRow:
    """
    Complete ML training row combining all features and targets.
    Designed for supervised and reinforcement learning models.
    """
    
    # Row identification
    row_id: str
    timestamp: datetime
    symbol: str
    
    # Market data features
    market_features: Dict[str, float] = field(default_factory=dict)
    
    # Indicator snapshots
    indicators: Dict[str, float] = field(default_factory=dict)
    
    # Strategy signals
    strategy_signals: Dict[str, float] = field(default_factory=dict)
    
    # Position/Portfolio features
    position_features: Dict[str, float] = field(default_factory=dict)
    
    # Risk metrics
    risk_features: Dict[str, float] = field(default_factory=dict)
    
    # Market regime
    market_regime: str = field(default="unknown")
    regime_confidence: float = field(default=0.5)
    
    # Trade outcomes (targets)
    trade_outcome: Optional[str] = None  # profitable, loss, breakeven
    price_direction: Optional[str] = None  # up, down, neutral
    return_1d: Optional[float] = None
    return_5d: Optional[float] = None
    
    # Rewards
    reward_signal: float = field(default=0.0)
    risk_adjusted_return: float = field(default=0.0)
    
    # Quality metrics
    feature_completeness: float = field(default=1.0)
    missing_indicator_count: int = field(default=0)
    missing_signal_count: int = field(default=0)
    data_quality_score: float = field(default=1.0)
    
    # Metadata
    split: str = field(default="train")  # train, val, test
    fold: int = field(default=0)
    sample_weight: float = field(default=1.0)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert row to dictionary."""
        return {
            "row_id": self.row_id,
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "market_features": self.market_features,
            "indicators": self.indicators,
            "strategy_signals": self.strategy_signals,
            "position_features": self.position_features,
            "risk_features": self.risk_features,
            "market_regime": self.market_regime,
            "regime_confidence": self.regime_confidence,
            "trade_outcome": self.trade_outcome,
            "price_direction": self.price_direction,
            "return_1d": self.return_1d,
            "return_5d": self.return_5d,
            "reward_signal": self.reward_signal,
            "risk_adjusted_return": self.risk_adjusted_return,
            "feature_completeness": self.feature_completeness,
            "missing_indicator_count": self.missing_indicator_count,
            "missing_signal_count": self.missing_signal_count,
            "data_quality_score": self.data_quality_score,
            "split": self.split,
            "fold": self.fold,
            "sample_weight": self.sample_weight,
        }
    
    def to_feature_dict(self) -> Dict[str, float]:
        """Get all features as a single flat dictionary."""
        features = {}
        
        # Add all feature groups with prefixes
        for key, val in self.market_features.items():
            features[f"mkt_{key}"] = val
        
        for key, val in self.indicators.items():
            features[f"ind_{key}"] = val
        
        for key, val in self.strategy_signals.items():
            features[f"sig_{key}"] = val
        
        for key, val in self.position_features.items():
            features[f"pos_{key}"] = val
        
        for key, val in self.risk_features.items():
            features[f"risk_{key}"] = val
        
        features[f"regime_{self.market_regime}"] = 1.0
        features["regime_confidence"] = self.regime_confidence
        
        return features
    
    def to_feature_vector(self) -> np.ndarray:
        """Convert to numpy feature vector."""
        feature_dict = self.to_feature_dict()
        # Sort by key for consistency
        sorted_features = sorted(feature_dict.items())
        values = [val for _, val in sorted_features]
        return np.array(values, dtype=np.float32)
    
    def get_feature_names(self) -> List[str]:
        """Get feature names in same order as feature vector."""
        feature_dict = self.to_feature_dict()
        sorted_features = sorted(feature_dict.items())
        return [name for name, _ in sorted_features]
    
    def is_complete(self, min_completeness: float = 0.8) -> bool:
        """Check if row has sufficient data quality."""
        return self.feature_completeness >= min_completeness and \
               self.data_quality_score >= min_completeness
    
    @classmethod
    def from_features(
        cls,
        row_id: str,
        timestamp: datetime,
        symbol: str,
        features: Dict[str, Any],
    ) -> "MLTrainingRow":
        """Create row from feature dictionary."""
        row = cls(row_id=row_id, timestamp=timestamp, symbol=symbol)
        
        # Parse feature dictionary
        for key, value in features.items():
            if key.startswith("mkt_"):
                row.market_features[key[4:]] = value
            elif key.startswith("ind_"):
                row.indicators[key[4:]] = value
            elif key.startswith("sig_"):
                row.strategy_signals[key[4:]] = value
            elif key.startswith("pos_"):
                row.position_features[key[4:]] = value
            elif key.startswith("risk_"):
                row.risk_features[key[5:]] = value
        
        return row


@dataclass
class MLDatasetBatch:
    """Batch of ML training rows."""
    
    batch_id: str
    rows: List[MLTrainingRow]
    
    batch_size: int = field(init=False)
    timestamp_range: tuple = field(init=False)
    
    def __post_init__(self):
        """Calculate batch statistics."""
        self.batch_size = len(self.rows)
        if self.rows:
            timestamps = [r.timestamp for r in self.rows]
            self.timestamp_range = (min(timestamps), max(timestamps))
    
    def to_feature_matrix(self) -> np.ndarray:
        """Convert batch to feature matrix."""
        vectors = [row.to_feature_vector() for row in self.rows]
        return np.vstack(vectors)
    
    def get_labels(self, target: str = "price_direction") -> np.ndarray:
        """Extract labels for target variable."""
        labels = []
        for row in self.rows:
            if target == "price_direction":
                labels.append(row.price_direction)
            elif target == "trade_outcome":
                labels.append(row.trade_outcome)
            elif target == "reward":
                labels.append(row.reward_signal)
            elif target == "return_1d":
                labels.append(row.return_1d)
            else:
                labels.append(None)
        
        return np.array(labels)
    
    def get_sample_weights(self) -> np.ndarray:
        """Get sample weights for training."""
        weights = [row.sample_weight for row in self.rows]
        return np.array(weights, dtype=np.float32)
    
    def get_split_mask(self, split: str) -> np.ndarray:
        """Get boolean mask for rows in specific split."""
        return np.array([row.split == split for row in self.rows])
    
    def to_dict_list(self) -> List[Dict[str, Any]]:
        """Convert batch to list of dictionaries."""
        return [row.to_dict() for row in self.rows]
