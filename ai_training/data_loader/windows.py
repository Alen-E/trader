"""
Training windows and dataset slicing.

Implements time-safe segmentation of training data.
No look-ahead bias.
Reproducible splits.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple
import pandas as pd
import numpy as np


@dataclass
class TrainingWindow:
    """Represents a time window for training/validation.
    
    Attributes:
        start_time: Window start (inclusive)
        end_time: Window end (inclusive)
        window_id: Unique identifier for this window
        is_train: Whether this is a training or validation window
        symbol: Trading symbol for this data
        strategy: Strategy name
    """
    
    start_time: datetime
    end_time: datetime
    window_id: str
    is_train: bool
    symbol: str
    strategy: str
    
    @property
    def duration_days(self) -> float:
        """Duration of window in days."""
        return (self.end_time - self.start_time).days
    
    def __str__(self) -> str:
        window_type = "TRAIN" if self.is_train else "VALID"
        return (
            f"{window_type}[{self.window_id}] "
            f"{self.symbol}@{self.strategy} "
            f"{self.start_time.date()} → {self.end_time.date()}"
        )


@dataclass
class DatasetSlice:
    """A slice of dataset for a specific training window.
    
    Attributes:
        data: DataFrame with features and targets
        window: Associated TrainingWindow
        metadata: Additional metadata about this slice
    """
    
    data: pd.DataFrame
    window: TrainingWindow
    metadata: dict
    
    @property
    def n_samples(self) -> int:
        """Number of samples in this slice."""
        return len(self.data)
    
    @property
    def feature_columns(self) -> List[str]:
        """Get feature columns (all except known targets/metadata)."""
        exclude = {
            'timestamp', 'symbol', 'market_regime', 'regime_confidence',
            'trade_outcome', 'price_direction', 'return_1d', 'return_5d',
            'reward_signal', 'risk_adjusted_return', 'split', 'fold',
            'sample_weight', 'row_id'
        }
        return [col for col in self.data.columns if col not in exclude]
    
    def get_features_and_targets(
        self,
        target_type: str = 'trade_outcome'
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Extract features and target for ML training.
        
        Args:
            target_type: Which column to use as target
                - 'trade_outcome': Classification task
                - 'return_5d': Regression task
                - 'market_regime': Regime classification
        
        Returns:
            Tuple of (features array, target array)
        """
        features = self.data[self.feature_columns].values
        
        if target_type not in self.data.columns:
            raise ValueError(f"Target '{target_type}' not in data columns")
        
        targets = self.data[target_type].values
        return features, targets
    
    def __str__(self) -> str:
        return (
            f"DatasetSlice({self.window.window_id}) "
            f"n_samples={self.n_samples}"
        )


class WindowGenerator:
    """Generates time-safe training windows.
    
    Walk-forward style: Train on past, validate on future.
    """
    
    def __init__(
        self,
        train_days: int = 252,  # 1 trading year
        test_days: int = 21,    # 1 trading month
        step_days: int = 5,     # Increment window by this much
        min_overlap: int = 0,   # Minimum overlap between windows
    ):
        """Initialize window generator.
        
        Args:
            train_days: Training window size
            test_days: Validation window size
            step_days: Steps forward for each new window
            min_overlap: Minimum overlap between consecutive windows
        """
        self.train_days = train_days
        self.test_days = test_days
        self.step_days = step_days
        self.min_overlap = min_overlap
    
    def generate_windows(
        self,
        data: pd.DataFrame,
        symbol: str,
        strategy: str,
        timestamp_column: str = 'timestamp'
    ) -> List[Tuple[TrainingWindow, TrainingWindow]]:
        """Generate walk-forward windows from data.
        
        Args:
            data: Full dataset with timestamp column
            symbol: Trading symbol
            strategy: Strategy name
            timestamp_column: Name of timestamp column
        
        Returns:
            List of (train_window, test_window) tuples
        """
        if len(data) < self.train_days + self.test_days:
            raise ValueError(
                f"Dataset too small: need {self.train_days + self.test_days} "
                f"days, have {len(data)} rows"
            )
        
        # Convert to datetime if needed
        if not pd.api.types.is_datetime64_any_dtype(data[timestamp_column]):
            data = data.copy()
            data[timestamp_column] = pd.to_datetime(data[timestamp_column])
        
        data = data.sort_values(timestamp_column).reset_index(drop=True)
        timestamps = data[timestamp_column].values
        
        windows = []
        idx = 0
        window_count = 0
        
        while idx + self.train_days + self.test_days <= len(data):
            # Training window
            train_start = pd.Timestamp(timestamps[idx])
            train_end = pd.Timestamp(timestamps[idx + self.train_days - 1])
            
            # Test window (immediately after training)
            test_start = pd.Timestamp(timestamps[idx + self.train_days])
            test_end = pd.Timestamp(
                timestamps[min(idx + self.train_days + self.test_days - 1,
                             len(data) - 1)]
            )
            
            train_window = TrainingWindow(
                start_time=train_start,
                end_time=train_end,
                window_id=f"{symbol}_{strategy}_train_{window_count}",
                is_train=True,
                symbol=symbol,
                strategy=strategy
            )
            
            test_window = TrainingWindow(
                start_time=test_start,
                end_time=test_end,
                window_id=f"{symbol}_{strategy}_test_{window_count}",
                is_train=False,
                symbol=symbol,
                strategy=strategy
            )
            
            windows.append((train_window, test_window))
            
            idx += self.step_days
            window_count += 1
        
        return windows
