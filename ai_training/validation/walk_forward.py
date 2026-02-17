"""
Walk-forward validation for ML models.

Implements time-series cross-validation for trading data.
Prevents look-ahead bias.
"""

from typing import List, Dict, Tuple, Optional
import numpy as np
import pandas as pd
from dataclasses import dataclass, field


@dataclass
class ValidationWindow:
    """Single validation window result."""
    
    window_id: str
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    train_size: int
    test_size: int
    metrics: Dict[str, float] = field(default_factory=dict)
    predictions: np.ndarray = None
    actuals: np.ndarray = None
    
    @property
    def sharpe_ratio(self) -> float:
        """Get Sharpe ratio if available."""
        return self.metrics.get('sharpe', np.nan)
    
    @property
    def accuracy(self) -> float:
        """Get accuracy if available."""
        return self.metrics.get('accuracy', np.nan)


class WalkForwardValidator:
    """Implements walk-forward validation for time-series data.
    
    Features:
    - No look-ahead bias
    - Time-ordered splits
    - Financial metrics
    - Out-of-sample testing
    """
    
    def __init__(
        self,
        train_window: int = 252,  # 1 year of trading data
        test_window: int = 21,     # 1 month
        step_size: int = 5,        # Rebalance every 5 days
    ):
        """Initialize validator.
        
        Args:
            train_window: Training window size (in periods)
            test_window: Testing window size (in periods)
            step_size: Step forward for each fold
        """
        self.train_window = train_window
        self.test_window = test_window
        self.step_size = step_size
        self.windows: List[ValidationWindow] = []
    
    def create_folds(
        self,
        data: pd.DataFrame,
        timestamp_col: str = 'timestamp',
        id_col: str = 'row_id'
    ) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """Create walk-forward folds from data.
        
        Args:
            data: Input data with timestamps
            timestamp_col: Name of timestamp column
            id_col: Name of ID column (used for fold identification)
        
        Returns:
            List of (train_df, test_df) tuples
        """
        if len(data) < self.train_window + self.test_window:
            raise ValueError(
                f"Data too small: need {self.train_window + self.test_window}, "
                f"have {len(data)}"
            )
        
        # Convert timestamps to datetime
        if not pd.api.types.is_datetime64_any_dtype(data[timestamp_col]):
            data = data.copy()
            data[timestamp_col] = pd.to_datetime(data[timestamp_col])
        
        # Sort by timestamp
        data = data.sort_values(timestamp_col).reset_index(drop=True)
        
        folds = []
        idx = 0
        fold_id = 0
        
        while idx + self.train_window + self.test_window <= len(data):
            # training window
            train_idx_start = idx
            train_idx_end = idx + self.train_window
            
            # Test window
            test_idx_start = train_idx_end
            test_idx_end = test_idx_start + self.test_window
            
            train_fold = data.iloc[train_idx_start:train_idx_end].copy()
            test_fold = data.iloc[test_idx_start:test_idx_end].copy()
            
            # Record window info
            window = ValidationWindow(
                window_id=f"fold_{fold_id}",
                train_start=data.iloc[train_idx_start][timestamp_col],
                train_end=data.iloc[train_idx_end - 1][timestamp_col],
                test_start=data.iloc[test_idx_start][timestamp_col],
                test_end=data.iloc[min(test_idx_end - 1, len(data) - 1)][timestamp_col],
                train_size=len(train_fold),
                test_size=len(test_fold),
            )
            
            self.windows.append(window)
            folds.append((train_fold, test_fold))
            
            # Step forward
            idx += self.step_size
            fold_id += 1
        
        return folds
    
    def get_windows_summary(self) -> pd.DataFrame:
        """Get summary of all validation windows.
        
        Returns:
            DataFrame with window details
        """
        data = {
            'window_id': [w.window_id for w in self.windows],
            'train_start': [w.train_start for w in self.windows],
            'train_end': [w.train_end for w in self.windows],
            'test_start': [w.test_start for w in self.windows],
            'test_end': [w.test_end for w in self.windows],
            'train_size': [w.train_size for w in self.windows],
            'test_size': [w.test_size for w in self.windows],
        }
        
        # Add metrics if available
        for metric_name in ['sharpe', 'accuracy', 'precision', 'recall', 'auc']:
            data[metric_name] = [
                w.metrics.get(metric_name, np.nan) for w in self.windows
            ]
        
        return pd.DataFrame(data)
    
    def aggregate_metrics(self) -> Dict[str, float]:
        """Aggregate metrics across all windows.
        
        Returns:
            Dict with mean, std, min, max of each metric
        """
        aggregated = {}
        
        # Collect all metric names
        all_metrics = set()
        for window in self.windows:
            all_metrics.update(window.metrics.keys())
        
        for metric in all_metrics:
            values = [w.metrics.get(metric, np.nan) for w in self.windows]
            values = [v for v in values if not np.isnan(v)]
            
            if values:
                aggregated[f'{metric}_mean'] = np.mean(values)
                aggregated[f'{metric}_std'] = np.std(values)
                aggregated[f'{metric}_min'] = np.min(values)
                aggregated[f'{metric}_max'] = np.max(values)
        
        return aggregated
