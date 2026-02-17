"""
Walk-forward backtesting framework.

Ensures proper train/test separation for strategy validation.
No look-ahead bias.
"""

import pandas as pd
import numpy as np
from typing import Tuple, Generator, Optional


class BacktestEngine:
    """
    Walk-forward backtesting with proper data separation.
    
    Prevents look-ahead bias by ensuring test data
    uses only past training data.
    """
    
    def __init__(self, min_train_size: int = 100):
        """
        Initialize backtest engine.
        
        Args:
            min_train_size: Minimum training bars required
        """
        self.min_train_size = min_train_size
    
    def walk_forward(
        self,
        df: pd.DataFrame,
        window: int,
        step: int = 1
    ) -> Generator[Tuple[pd.DataFrame, pd.DataFrame], None, None]:
        """
        Walk-forward splitting iterator.
        
        At each step:
        - train = all bars up to i
        - test = single bar at i
        
        This ensures NO look-ahead bias.
        
        Args:
            df: Full DataFrame with features
            window: Minimum training window size
            step: Test window step (default 1 = bar-by-bar)
        
        Yields:
            Tuple of (train_df, test_df)
        """
        if len(df) < window + 1:
            raise ValueError(
                f"Data length ({len(df)}) must be > window ({window})"
            )
        
        for i in range(window, len(df), step):
            train = df.iloc[:i].copy()  # All data up to i
            test = df.iloc[i:i+step].copy()  # Only future bar(s)
            
            yield train, test
    
    def expanding_window(
        self,
        df: pd.DataFrame,
        initial_window: int
    ) -> Generator[Tuple[pd.DataFrame, pd.DataFrame], None, None]:
        """
        Expanding window (growing train set).
        
        Args:
            df: Full DataFrame
            initial_window: Starting training window
        
        Yields:
            Tuple of (train_df, test_df)
        """
        for i in range(initial_window, len(df)):
            train = df.iloc[:i].copy()
            test = df.iloc[i:i+1].copy()
            yield train, test
    
    def rolling_window(
        self,
        df: pd.DataFrame,
        train_window: int,
        test_window: int = 1
    ) -> Generator[Tuple[pd.DataFrame, pd.DataFrame], None, None]:
        """
        Rolling window (fixed-size train set).
        
        Args:
            df: Full DataFrame
            train_window: Training window size
            test_window: Test window size
        
        Yields:
            Tuple of (train_df, test_df)
        """
        for i in range(train_window, len(df) - test_window + 1):
            train = df.iloc[i-train_window:i].copy()
            test = df.iloc[i:i+test_window].copy()
            yield train, test
    
    def purged_kfold(
        self,
        df: pd.DataFrame,
        n_splits: int = 5,
        embargo: int = 5
    ) -> Generator[Tuple[pd.DataFrame, pd.DataFrame], None, None]:
        """
        K-Fold cross-validation with purging and embargo.
        
        Removes look-ahead bias by:
        - Purging: removing training data near test period
        - Embargo: adding buffer between train and test
        
        Args:
            df: Full DataFrame
            n_splits: Number of folds
            embargo: Buffer bars between train and test
        
        Yields:
            Tuple of (train_df, test_df)
        """
        fold_size = len(df) // n_splits
        
        for fold in range(n_splits):
            # Test set
            test_start = fold * fold_size
            test_end = test_start + fold_size if fold < n_splits - 1 else len(df)
            test = df.iloc[test_start:test_end].copy()
            
            # Training set (everything except test + embargo)
            embargo_start = max(0, test_start - embargo)
            embargo_end = min(len(df), test_end + embargo)
            
            before = df.iloc[:embargo_start].copy()
            after = df.iloc[embargo_end:].copy()
            
            train = pd.concat([before, after], ignore_index=True)
            
            if len(train) > 0 and len(test) > 0:
                yield train, test
    
    def validate_no_lookahead(
        self,
        train: pd.DataFrame,
        test: pd.DataFrame
    ) -> bool:
        """
        Validate no look-ahead bias in split.
        
        Args:
            train: Training DataFrame
            test: Test DataFrame
        
        Returns:
            True if properly separated, raises otherwise
        """
        if len(train) == 0 or len(test) == 0:
            raise ValueError("Train or test is empty")
        
        # Check open_time is monotonic
        if "open_time" in train.columns and "open_time" in test.columns:
            train_max_time = train["open_time"].max()
            test_min_time = test["open_time"].min()
            
            if train_max_time >= test_min_time:
                raise ValueError(
                    f"Look-ahead bias detected: "
                    f"train ends at {train_max_time}, "
                    f"test starts at {test_min_time}"
                )
        
        return True
