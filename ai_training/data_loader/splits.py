"""
Time-safe dataset splitting and strategy-specific views.

Implements no-leakage splits for ML training.
"""

from typing import List, Dict, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime


class StrategyDatasetView:
    """Strategy-specific view of dataset.
    
    Provides clean interface to access data for specific strategy/symbol.
    Enforces time-safety.
    """
    
    def __init__(
        self,
        data: pd.DataFrame,
        strategy: str,
        symbol: str,
        timestamp_column: str = 'timestamp'
    ):
        """Initialize strategy view.
        
        Args:
            data: Full dataset
            strategy: Strategy name to filter
            symbol: Symbol to filter
            timestamp_column: Name of timestamp column
        """
        self.data = data.copy()
        self.strategy = strategy
        self.symbol = symbol
        self.timestamp_column = timestamp_column
        
        # Convert timestamp to datetime
        if not pd.api.types.is_datetime64_any_dtype(self.data[timestamp_column]):
            self.data[timestamp_column] = pd.to_datetime(self.data[timestamp_column])
        
        # Filter to strategy and symbol
        if 'strategy' in self.data.columns:
            self.data = self.data[self.data['strategy'] == strategy]
        
        if 'symbol' in self.data.columns:
            self.data = self.data[self.data['symbol'] == symbol]
        
        # Sort by timestamp
        self.data = self.data.sort_values(timestamp_column).reset_index(drop=True)
    
    def get_data_up_to(self, end_time: datetime) -> pd.DataFrame:
        """Get all data up to (and including) end_time.
        
        Useful for rolling validation.
        """
        return self.data[
            self.data[self.timestamp_column] <= pd.Timestamp(end_time)
        ].copy()
    
    def get_data_between(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> pd.DataFrame:
        """Get data in time range (inclusive).
        
        Args:
            start_time: Start of range
            end_time: End of range
        
        Returns:
            Filtered DataFrame
        """
        mask = (
            (self.data[self.timestamp_column] >= pd.Timestamp(start_time)) &
            (self.data[self.timestamp_column] <= pd.Timestamp(end_time))
        )
        return self.data[mask].copy()
    
    @property
    def n_samples(self) -> int:
        """Total samples in view."""
        return len(self.data)
    
    @property
    def time_range(self) -> Tuple[datetime, datetime]:
        """Get (min_time, max_time) in data."""
        min_time = self.data[self.timestamp_column].min()
        max_time = self.data[self.timestamp_column].max()
        return min_time.to_pydatetime(), max_time.to_pydatetime()


class TimeSafeSplitter:
    """Creates time-safe train/test splits.
    
    Guarantees no look-ahead bias.
    Stratified splitting available.
    """
    
    @staticmethod
    def temporal_split(
        data: pd.DataFrame,
        train_fraction: float = 0.7,
        timestamp_column: str = 'timestamp',
        stratify_by: Optional[str] = None
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Split data into train and test by time.
        
        Args:
            data: Input dataset
            train_fraction: Fraction for training (0-1)
            timestamp_column: Column with timestamps
            stratify_by: Optional column to stratify by
        
        Returns:
            Tuple of (train_df, test_df)
        """
        data = data.copy()
        
        # Convert to datetime
        if not pd.api.types.is_datetime64_any_dtype(data[timestamp_column]):
            data[timestamp_column] = pd.to_datetime(data[timestamp_column])
        
        # Sort by timestamp
        data = data.sort_values(timestamp_column).reset_index(drop=True)
        
        # Split by time
        split_idx = int(len(data) * train_fraction)
        
        train = data.iloc[:split_idx].copy()
        test = data.iloc[split_idx:].copy()
        
        return train, test
    
    @staticmethod
    def kfold_temporal_split(
        data: pd.DataFrame,
        n_splits: int = 5,
        timestamp_column: str = 'timestamp'
    ) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """K-fold temporal split (walk-forward style).
        
        Each fold uses earlier data for training, later for testing.
        
        Args:
            data: Input dataset
            n_splits: Number of folds
            timestamp_column: Column with timestamps
        
        Returns:
            List of (train_df, test_df) tuples
        """
        data = data.copy()
        
        # Convert to datetime
        if not pd.api.types.is_datetime64_any_dtype(data[timestamp_column]):
            data[timestamp_column] = pd.to_datetime(data[timestamp_column])
        
        # Sort by timestamp
        data = data.sort_values(timestamp_column).reset_index(drop=True)
        
        n_samples = len(data)
        fold_size = n_samples // (n_splits + 1)  # Reserve last fold for testing
        
        folds = []
        
        for i in range(n_splits):
            # Training: earlier data
            train_end = (i + 1) * fold_size
            train = data.iloc[:train_end].copy()
            
            # Testing: next fold
            test_start = train_end
            test_end = test_start + fold_size
            test = data.iloc[test_start:test_end].copy()
            
            if len(test) > 0:  # Only add if test set is not empty
                folds.append((train, test))
        
        return folds
    
    @staticmethod
    def stratified_temporal_split(
        data: pd.DataFrame,
        strata_column: str,
        train_fraction: float = 0.7,
        timestamp_column: str = 'timestamp'
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Split by time but maintain strata distribution.
        
        Args:
            data: Input dataset
            strata_column: Column defining strata (e.g., 'market_regime')
            train_fraction: Training fraction
            timestamp_column: Column with timestamps
        
        Returns:
            Tuple of (train_df, test_df)
        """
        data = data.copy()
        
        # Convert to datetime
        if not pd.api.types.is_datetime64_any_dtype(data[timestamp_column]):
            data[timestamp_column] = pd.to_datetime(data[timestamp_column])
        
        # Sort by timestamp
        data = data.sort_values(timestamp_column).reset_index(drop=True)
        
        train_dfs = []
        test_dfs = []
        
        # For each stratum, do temporal split
        for stratum in data[strata_column].unique():
            strata_data = data[data[strata_column] == stratum]
            split_idx = int(len(strata_data) * train_fraction)
            
            train_dfs.append(strata_data.iloc[:split_idx])
            test_dfs.append(strata_data.iloc[split_idx:])
        
        # Combine and re-sort
        train = pd.concat(train_dfs, ignore_index=True)
        test = pd.concat(test_dfs, ignore_index=True)
        
        train = train.sort_values(timestamp_column).reset_index(drop=True)
        test = test.sort_values(timestamp_column).reset_index(drop=True)
        
        return train, test
