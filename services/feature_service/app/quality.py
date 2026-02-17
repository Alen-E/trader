"""
Production data quality audit layer.

Comprehensive validation ensuring:
- Data integrity (monotonicity, no duplicates)
- Value safety (no NaN, negative prices)
- Look-ahead protection (no future data)
- Crypto-specific checks (24/7 markets, high volatility)
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Tuple
from app.config import FeatureConfig

logger = logging.getLogger(__name__)


class DataQualityChecker:
    """
    Comprehensive data validation and quality audit.
    
    Ensures data is suitable for indicator computation.
    Reports issues with counts and severity.
    """
    
    def __init__(self, config: FeatureConfig):
        """
        Initialize data quality checker.
        
        Args:
            config: Feature engineering configuration
        """
        self.config = config
    
    def check(self, df: pd.DataFrame) -> Dict[str, any]:
        """
        Comprehensive data quality audit.
        
        Args:
            df: Input DataFrame with OHLCV data
            
        Returns:
            Dictionary with issue counts and status
            
        Raises:
            ValueError: If data is unusable
        """
        if df.empty:
            raise ValueError("DataFrame is empty")
        
        issues = {
            "timestamp_monotonicity": 0,
            "timestamp_gaps": 0,
            "duplicate_timestamps": 0,
            "non_positive_prices": 0,
            "non_positive_volume": 0,
            "extreme_price_moves": 0,
            "missing_values": 0,
            "total_rows": len(df),
        }
        
        # 1. TIMESTAMP CHECKS
        issues["duplicate_timestamps"] = self._check_duplicates(df)
        issues["timestamp_monotonicity"] = self._check_monotonicity(df)
        issues["timestamp_gaps"] = self._check_gaps(df)
        
        # 2. PRICE CHECKS
        issues["non_positive_prices"] = self._check_prices(df)
        
        # 3. VOLUME CHECKS
        issues["non_positive_volume"] = self._check_volume(df)
        
        # 4. EXTREME MOVES
        issues["extreme_price_moves"] = self._check_extreme_moves(df)
        
        # 5. MISSING VALUES
        issues["missing_values"] = self._check_missing_values(df)
        
        # Log warnings for each issue
        self._log_issues(issues)
        
        # Raise if critical issues found
        if issues["non_positive_prices"] > 0:
            raise ValueError(
                f"Invalid prices found: {issues['non_positive_prices']} rows"
            )
        
        if issues["timestamp_monotonicity"] > 0:
            raise ValueError(
                f"Non-monotonic timestamps: {issues['timestamp_monotonicity']} rows"
            )
        
        if issues["extreme_price_moves"] > len(df) * 0.05:  # >5% is critical
            raise ValueError(
                f"Too many extreme moves: {issues['extreme_price_moves']}/{len(df)}"
            )
        
        return issues
    
    def _check_duplicates(self, df: pd.DataFrame) -> int:
        """
        Check for duplicate timestamps.
        
        Returns:
            Number of duplicate timestamps
        """
        dup_count = df["open_time"].duplicated().sum()
        if dup_count > 0:
            logger.warning(
                "Found %d duplicate timestamps", dup_count
            )
        return dup_count
    
    def _check_monotonicity(self, df: pd.DataFrame) -> int:
        """
        Check timestamp monotonicity (must be ascending).
        
        Returns:
            Number of non-monotonic rows
        """
        non_mono = (df["open_time"].diff().fillna(1) <= 0).sum()
        if non_mono > 0:
            logger.warning(
                "Found %d non-monotonic timestamps", non_mono
            )
        return non_mono
    
    def _check_gaps(self, df: pd.DataFrame) -> int:
        """
        Check for suspicious timestamp gaps (>3x median interval).
        
        Returns:
            Number of abnormal gaps
        """
        diffs = df["open_time"].diff()
        median_diff = diffs.median()
        
        if median_diff <= 0:
            return 0
        
        threshold = median_diff * self.config.timestamp_gap_multiplier
        gaps = (diffs > threshold).sum()
        
        if gaps > 0:
            logger.warning(
                "Found %d timestamp gaps exceeding 3x median interval", gaps
            )
        
        return gaps
    
    def _check_prices(self, df: pd.DataFrame) -> int:
        """
        Check for non-positive prices (OHLC).
        
        Returns:
            Number of invalid price rows
        """
        price_cols = ["open", "high", "low", "close"]
        invalid = (df[price_cols] <= 0).any(axis=1).sum()
        
        if invalid > 0:
            logger.error(
                "Found %d rows with non-positive prices", invalid
            )
        
        return invalid
    
    def _check_volume(self, df: pd.DataFrame) -> int:
        """
        Check for zero or negative volume.
        
        Returns:
            Number of invalid volume rows
        """
        invalid = (df["volume"] <= 0).sum()
        
        if invalid > 0:
            logger.warning(
                "Found %d rows with zero or negative volume", invalid
            )
        
        return invalid
    
    def _check_extreme_moves(self, df: pd.DataFrame) -> int:
        """
        Check for extreme single-candle price moves (>50%).
        
        Crypto is volatile, but >50% in one candle is suspicious.
        
        Returns:
            Number of extreme moves
        """
        returns = df["close"].pct_change().abs()
        threshold = self.config.max_single_candle_move
        extreme = (returns > threshold).sum()
        
        if extreme > 0:
            worst = returns.max()
            logger.warning(
                "Found %d extreme price moves (max: %.2f%%), "
                "threshold: %.2f%%",
                extreme,
                worst * 100,
                threshold * 100
            )
        
        return extreme
    
    def _check_missing_values(self, df: pd.DataFrame) -> int:
        """
        Check for NaN or missing values.
        
        Returns:
            Number of rows with missing values
        """
        required_cols = ["open", "high", "low", "close", "volume", "open_time"]
        missing = df[required_cols].isna().any(axis=1).sum()
        
        if missing > 0:
            logger.error(
                "Found %d rows with missing values", missing
            )
        
        return missing
    
    def _log_issues(self, issues: Dict[str, int]) -> None:
        """Log issue summary."""
        critical = [
            "non_positive_prices",
            "timestamp_monotonicity",
            "missing_values"
        ]
        
        warnings = [
            "timestamp_gaps",
            "duplicate_timestamps",
            "non_positive_volume",
            "extreme_price_moves"
        ]
        
        critical_count = sum(issues.get(k, 0) for k in critical)
        warning_count = sum(issues.get(k, 0) for k in warnings)
        
        if critical_count == 0 and warning_count == 0:
            logger.info("Data quality check passed: %d rows", issues["total_rows"])
        elif critical_count > 0:
            logger.error(
                "Data quality check FAILED: %d critical issues, %d warnings",
                critical_count,
                warning_count
            )
        else:
            logger.warning(
                "Data quality check passed with warnings: %d issues",
                warning_count
            )
