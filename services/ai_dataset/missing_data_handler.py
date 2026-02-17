"""
Missing Data Handler - Safe handling of missing/null values in ML datasets.
Provides imputation, filtering, and quality scoring.
"""

from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import numpy as np
from enum import Enum


class ImputationStrategy(str, Enum):
    """Strategies for handling missing data."""
    DROP = "drop"  # Drop rows with missing values
    FORWARD_FILL = "forward_fill"  # Use previous value
    BACKWARD_FILL = "backward_fill"  # Use next value
    LINEAR_INTERPOLATE = "linear_interpolate"  # Linear interpolation
    MEAN_FILL = "mean_fill"  # Use column mean
    MEDIAN_FILL = "median_fill"  # Use column median
    ZERO_FILL = "zero_fill"  # Fill with zero
    DROP_COLUMN = "drop_column"  # Drop entire column


class MissingDataHandler:
    """Handles missing data in ML datasets."""
    
    def __init__(
        self,
        default_strategy: ImputationStrategy = ImputationStrategy.DROP,
        min_completeness: float = 0.8,
    ):
        """
        Initialize handler.
        
        Args:
            default_strategy: Default imputation strategy
            min_completeness: Minimum data completeness threshold (0-1)
        """
        self.default_strategy = default_strategy
        self.min_completeness = min_completeness
    
    def analyze_missing_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze missing data patterns.
        
        Returns:
            Dict with missing data statistics
        """
        missing_counts = df.isnull().sum()
        total_rows = len(df)
        
        analysis = {
            "total_rows": total_rows,
            "total_columns": len(df.columns),
            "columns_with_missing": missing_counts[missing_counts > 0].to_dict(),
            "total_missing_cells": missing_counts.sum(),
            "missing_percentage": (missing_counts.sum() / (total_rows * len(df.columns))) * 100,
            "column_completeness": (1 - missing_counts / total_rows).to_dict(),
            "row_completeness": (1 - df.isnull().sum(axis=1) / len(df.columns)).describe().to_dict(),
        }
        
        return analysis
    
    def filter_by_completeness(
        self,
        df: pd.DataFrame,
        min_completeness: Optional[float] = None,
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Filter rows by data completeness.
        
        Args:
            df: Input DataFrame
            min_completeness: Minimum completeness threshold (uses default if None)
        
        Returns:
            Tuple of (complete_rows, incomplete_rows)
        """
        threshold = min_completeness or self.min_completeness
        
        # Calculate completeness for each row
        row_completeness = 1 - (df.isnull().sum(axis=1) / len(df.columns))
        
        complete_mask = row_completeness >= threshold
        complete_df = df[complete_mask].copy()
        incomplete_df = df[~complete_mask].copy()
        
        return complete_df, incomplete_df
    
    def impute_column(
        self,
        series: pd.Series,
        strategy: ImputationStrategy,
    ) -> pd.Series:
        """
        Impute missing values in a single column.
        
        Args:
            series: Series with missing values
            strategy: Imputation strategy
        
        Returns:
            Series with values imputed
        """
        if strategy == ImputationStrategy.DROP:
            return series.dropna()
        
        elif strategy == ImputationStrategy.FORWARD_FILL:
            return series.fillna(method='ffill')
        
        elif strategy == ImputationStrategy.BACKWARD_FILL:
            return series.fillna(method='bfill')
        
        elif strategy == ImputationStrategy.LINEAR_INTERPOLATE:
            return series.interpolate(method='linear')
        
        elif strategy == ImputationStrategy.MEAN_FILL:
            return series.fillna(series.mean())
        
        elif strategy == ImputationStrategy.MEDIAN_FILL:
            return series.fillna(series.median())
        
        elif strategy == ImputationStrategy.ZERO_FILL:
            return series.fillna(0)
        
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
    
    def impute_dataframe(
        self,
        df: pd.DataFrame,
        strategies: Dict[str, ImputationStrategy] = None,
        default_strategy: ImputationStrategy = None,
    ) -> pd.DataFrame:
        """
        Impute missing values across DataFrame.
        
        Args:
            df: Input DataFrame
            strategies: Dict of column -> strategy
            default_strategy: Default strategy for columns not in dict
        
        Returns:
            DataFrame with imputed values
        """
        result = df.copy()
        strategy = default_strategy or self.default_strategy
        strategies = strategies or {}
        
        for col in result.columns:
            col_strategy = strategies.get(col, strategy)
            
            if col_strategy == ImputationStrategy.DROP_COLUMN:
                result = result.drop(col, axis=1)
            elif result[col].isnull().any():
                result[col] = self.impute_column(result[col], col_strategy)
        
        return result
    
    def identify_outliers(
        self,
        df: pd.DataFrame,
        numeric_columns: List[str],
        method: str = "iqr",
        threshold: float = 1.5,
    ) -> pd.DataFrame:
        """
        Identify outliers in numeric columns.
        
        Args:
            df: Input DataFrame
            numeric_columns: Columns to check for outliers
            method: 'iqr' or 'zscore'
            threshold: Threshold for outlier detection
        
        Returns:
            DataFrame with 'is_outlier' column
        """
        result = df.copy()
        result['is_outlier'] = False
        
        for col in numeric_columns:
            if col not in result.columns:
                continue
            
            if method == "iqr":
                Q1 = result[col].quantile(0.25)
                Q3 = result[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - threshold * IQR
                upper = Q3 + threshold * IQR
                
                outliers = (result[col] < lower) | (result[col] > upper)
                result.loc[outliers, 'is_outlier'] = True
            
            elif method == "zscore":
                z_scores = np.abs((result[col] - result[col].mean()) / result[col].std())
                outliers = z_scores > threshold
                result.loc[outliers, 'is_outlier'] = True
        
        return result
    
    def handle_missing_safely(
        self,
        df: pd.DataFrame,
        strategies: Dict[str, ImputationStrategy] = None,
        min_completeness: float = None,
        drop_rows_with_target_missing: bool = True,
        target_columns: List[str] = None,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Handle missing data safely with quality metrics.
        
        Args:
            df: Input DataFrame
            strategies: Column-specific strategies
            min_completeness: Minimum row completeness
            drop_rows_with_target_missing: Drop rows with missing target
            target_columns: Columns that must not be missing (targets)
        
        Returns:
            Tuple of (processed_df, metadata)
        """
        metadata = {}
        result = df.copy()
        
        # Store original shape
        metadata["original_shape"] = result.shape
        
        # Drop rows with missing target
        if drop_rows_with_target_missing and target_columns:
            for col in target_columns:
                if col in result.columns:
                    result = result.dropna(subset=[col])
        
        # Filter by completeness
        threshold = min_completeness or self.min_completeness
        result, incomplete = self.filter_by_completeness(result, threshold)
        
        metadata["rows_dropped_completeness"] = len(incomplete)
        
        # Impute remaining missing values
        result = self.impute_dataframe(result, strategies)
        
        # Calculate quality metrics
        metadata["final_shape"] = result.shape
        metadata["rows_retained"] = len(result)
        metadata["columns_retained"] = len(result.columns)
        missing_after = result.isnull().sum().sum()
        metadata["missing_cells_after"] = missing_after
        
        return result, metadata


class FeatureQualityScorer:
    """Scores data quality for ML features."""
    
    @staticmethod
    def score_row_quality(row: pd.Series) -> float:
        """
        Score single row quality (0-1).
        
        Higher score = better quality.
        """
        # Completeness
        completeness = 1 - (row.isnull().sum() / len(row))
        
        # No NaN values is perfect
        if row.isnull().sum() == 0:
            return 1.0
        
        return completeness
    
    @staticmethod
    def score_dataframe_quality(df: pd.DataFrame) -> Dict[str, float]:
        """Score overall DataFrame quality."""
        scores = {
            "overall": 1.0,
            "completeness": 1.0 - (df.isnull().sum().sum() / (len(df) * len(df.columns))),
            "column_completeness": {},
            "row_quality_mean": 0.0,
            "row_quality_std": 0.0,
        }
        
        # Per-column completeness
        for col in df.columns:
            scores["column_completeness"][col] = 1.0 - (df[col].isnull().sum() / len(df))
        
        # Row quality statistics
        row_quality = 1 - (df.isnull().sum(axis=1) / len(df.columns))
        scores["row_quality_mean"] = row_quality.mean()
        scores["row_quality_std"] = row_quality.std()
        
        # Overall score (weighted)
        scores["overall"] = 0.7 * scores["completeness"] + \
                          0.3 * scores["row_quality_mean"]
        
        return scores
    
    @staticmethod
    def add_quality_scores(df: pd.DataFrame) -> pd.DataFrame:
        """Add quality score columns to DataFrame."""
        result = df.copy()
        
        # Row completeness
        result['_row_completeness'] = 1 - (df.isnull().sum(axis=1) / len(df.columns))
        
        # Row data quality score (0-1)
        result['_data_quality_score'] = result['_row_completeness']
        
        return result
