"""
Dataset Row Schema - Complete row for ML training datasets.
Combines market, position, risk, execution, reward, and labels into unified rows.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional

from .market_features import MarketFeatures
from .position_features import PortfolioState
from .risk_features import RiskSnapshot
from .execution_features import Execution
from .reward_schema import RewardSignal
from .labels import LabeledDataPoint


@dataclass
class DatasetRow:
    """Complete training dataset row combining all features and labels."""
    
    # Row identification
    row_id: str
    timestamp: datetime
    symbol: str
    
    # Feature sets
    market_features: Optional[MarketFeatures] = None
    position_state: Optional[PortfolioState] = None
    risk_snapshot: Optional[RiskSnapshot] = None
    
    # Execution data
    recent_executions: List[Execution] = field(default_factory=list)
    
    # Reward signal
    reward: Optional[RewardSignal] = None
    
    # Labels for supervised learning
    labeled_point: Optional[LabeledDataPoint] = None
    
    # Feature engineering
    computed_features: Dict[str, Any] = field(default_factory=dict)
    derived_metrics: Dict[str, float] = field(default_factory=dict)
    
    # Data quality
    feature_completeness: float = 1.0  # % of features available
    missing_features: List[str] = field(default_factory=list)
    anomaly_flags: Dict[str, bool] = field(default_factory=dict)
    
    # Temporal context
    lookback_period: int = 20  # Periods of history included
    lookahead_period: int = 5  # Periods ahead for label
    
    # Metadata
    split: str = "train"  # train/val/test
    fold: int = 0  # Cross-validation fold
    weight: float = 1.0  # Sample weight for training
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert row to dictionary for storage/serialization."""
        return {
            "row_id": self.row_id,
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "market_features": self.market_features.to_dict() if self.market_features else None,
            "position_state": self.position_state.to_dict() if self.position_state else None,
            "risk_snapshot": self.risk_snapshot.to_dict() if self.risk_snapshot else None,
            "recent_executions": [e.to_dict() for e in self.recent_executions],
            "reward": self.reward.to_dict() if self.reward else None,
            "labeled_point": self.labeled_point.to_dict() if self.labeled_point else None,
            "computed_features": self.computed_features,
            "derived_metrics": self.derived_metrics,
            "feature_completeness": self.feature_completeness,
            "missing_features": self.missing_features,
            "anomaly_flags": self.anomaly_flags,
            "lookback_period": self.lookback_period,
            "lookahead_period": self.lookahead_period,
            "split": self.split,
            "fold": self.fold,
            "weight": self.weight,
        }
    
    def to_feature_vector(self) -> List[float]:
        """Convert row to flat feature vector for ML models."""
        features = []
        
        # Market features
        if self.market_features:
            mf = self.market_features
            features.extend([
                mf.last_price,
                mf.volume,
                mf.sma_5,
                mf.sma_20,
                mf.sma_50,
                mf.rsi_14,
                mf.macd,
                mf.atr_14,
                mf.bollinger_bandwidth,
                mf.return_1d,
                mf.return_5d,
            ])
        
        # Position state
        if self.position_state:
            ps = self.position_state
            features.extend([
                ps.total_notional_value,
                ps.total_cash,
                ps.total_equity,
                ps.num_positions,
                ps.unrealized_pnl,
                ps.total_pnl_pct,
                ps.position_concentration,
                ps.num_long_positions,
            ])
        
        # Risk metrics
        if self.risk_snapshot:
            rs = self.risk_snapshot
            features.extend([
                rs.var.var_95,
                rs.volatility,
                rs.sharpe_ratio,
                rs.drawdown.current_drawdown,
                rs.concentration.largest_position_pct,
            ])
        
        # Computed features
        features.extend(self.computed_features.values())
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Get feature names for flat feature vector."""
        names = []
        
        # Market features
        if self.market_features:
            names.extend([
                "market_last_price",
                "market_volume",
                "market_sma_5",
                "market_sma_20",
                "market_sma_50",
                "market_rsi_14",
                "market_macd",
                "market_atr_14",
                "market_bollinger_bandwidth",
                "market_return_1d",
                "market_return_5d",
            ])
        
        # Position features
        if self.position_state:
            names.extend([
                "position_total_notional",
                "position_total_cash",
                "position_total_equity",
                "position_num_positions",
                "position_unrealized_pnl",
                "position_total_pnl_pct",
                "position_concentration",
                "position_num_long",
            ])
        
        # Risk features
        if self.risk_snapshot:
            names.extend([
                "risk_var_95",
                "risk_volatility",
                "risk_sharpe",
                "risk_current_drawdown",
                "risk_largest_position_pct",
            ])
        
        # Computed features
        names.extend(self.computed_features.keys())
        
        return names


@dataclass
class DatasetBatch:
    """Batch of dataset rows for training."""
    
    batch_id: str
    rows: List[DatasetRow]
    batch_size: int = field(init=False)
    
    # Batch statistics
    timestamp_range: tuple = field(init=False)  # (start, end)
    symbols: List[str] = field(init=False)
    splits: Dict[str, int] = field(init=False)  # Distribution of train/val/test
    
    # Feature statistics
    feature_stats: Dict[str, Dict[str, float]] = field(default_factory=dict)
    
    def __post_init__(self):
        """Calculate batch statistics."""
        self.batch_size = len(self.rows)
        
        if self.rows:
            timestamps = [r.timestamp for r in self.rows]
            self.timestamp_range = (min(timestamps), max(timestamps))
            
            self.symbols = list(set(r.symbol for r in self.rows))
            
            splits = {}
            for row in self.rows:
                splits[row.split] = splits.get(row.split, 0) + 1
            self.splits = splits
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert batch to dictionary."""
        return {
            "batch_id": self.batch_id,
            "batch_size": self.batch_size,
            "timestamp_range": [self.timestamp_range[0].isoformat(), self.timestamp_range[1].isoformat()],
            "symbols": self.symbols,
            "splits": self.splits,
            "feature_stats": self.feature_stats,
            "rows": [r.to_dict() for r in self.rows],
        }
    
    def to_feature_matrix(self) -> List[List[float]]:
        """Convert batch to feature matrix (rows x features)."""
        return [row.to_feature_vector() for row in self.rows]
    
    def get_labels(self) -> List[Any]:
        """Extract labels from batch."""
        labels = []
        for row in self.rows:
            if row.labeled_point and row.labeled_point.primary_label:
                labels.append(row.labeled_point.primary_label.value)
            else:
                labels.append(None)
        return labels
    
    def get_sample_weights(self) -> List[float]:
        """Get sample weights for training."""
        return [row.weight for row in self.rows]


# Dataset configuration
DATASET_CONFIG = {
    "version": "1.0",
    "lookback_periods": 20,
    "lookahead_periods": 5,
    "min_feature_completeness": 0.8,
    "max_missing_features": 5,
    "train_val_test_split": (0.7, 0.15, 0.15),
}
