"""
Feature pipeline for ML training.

Handles:
- Numeric normalization
- Categorical encoding
- Rolling window features
- Feature versioning
- Reproducible transformations
"""

import pickle
import hashlib
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
import pandas as pd
import numpy as np
from datetime import datetime
import json


@dataclass
class FeatureConfig:
    """Configuration for feature pipeline.
    
    Attributes:
        numeric_features: Features to normalize
        categorical_features: Features to encode
        rolling_windows: Sizes for rolling statistics
        version: Feature schema version
        description: Feature set description
    """
    
    numeric_features: List[str]
    categorical_features: List[str]
    rolling_windows: List[int]
    version: str = "1.0.0"
    description: str = "Default feature configuration"
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: Dict) -> 'FeatureConfig':
        """Create from dictionary."""
        return cls(**d)


class NumericScaler:
    """Normalizes numeric features.
    
    Fit on training data, applies to all splits.
    """
    
    def __init__(self, method: str = 'standardize'):
        """Initialize scaler.
        
        Args:
            method: 'standardize' (z-score) or 'minmax' (0-1)
        """
        self.method = method
        self.mean_ = None
        self.std_ = None
        self.min_ = None
        self.max_ = None
        self.is_fitted = False
    
    def fit(self, X: np.ndarray) -> 'NumericScaler':
        """Fit scaler on training data.
        
        Args:
            X: Input array (n_samples, n_features)
        
        Returns:
            self
        """
        if self.method == 'standardize':
            self.mean_ = np.nanmean(X, axis=0)
            self.std_ = np.nanstd(X, axis=0)
            self.std_[self.std_ == 0] = 1  # Avoid division by zero
        
        elif self.method == 'minmax':
            self.min_ = np.nanmin(X, axis=0)
            self.max_ = np.nanmax(X, axis=0)
            self.max_ = self.max_ - self.min_
            self.max_[self.max_ == 0] = 1  # Avoid division by zero
        
        self.is_fitted = True
        return self
    
    def transform(self, X: np.ndarray) -> np.ndarray:
        """Transform data using fitted parameters.
        
        Args:
            X: Input array
        
        Returns:
            Transformed array
        """
        if not self.is_fitted:
            raise ValueError("Scaler must be fitted before transform")
        
        X_scaled = X.copy().astype(np.float32)
        
        if self.method == 'standardize':
            X_scaled = (X_scaled - self.mean_) / self.std_
        
        elif self.method == 'minmax':
            X_scaled = (X_scaled - self.min_) / self.max_
        
        return X_scaled
    
    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        """Fit and transform in one step."""
        return self.fit(X).transform(X)


class FeatureTransformer:
    """Main feature transformation pipeline.
    
    Fit/transform lifecycle:
    - fit on training data
    - transform training data
    - transform validation/test data with same parameters
    """
    
    def __init__(self, config: FeatureConfig):
        """Initialize transformer.
        
        Args:
            config: Feature pipeline configuration
        """
        self.config = config
        self.scalers: Dict[str, NumericScaler] = {}
        self.encoders: Dict[str, Dict] = {}
        self.rolling_stats_: Dict = {}
        self.is_fitted = False
        self.feature_hash_ = None
    
    def fit(self, X: pd.DataFrame) -> 'FeatureTransformer':
        """Fit transformer on training data.
        
        Args:
            X: Training DataFrame with raw features
        
        Returns:
            self
        """
        # Fit scalers for numeric features
        for feat in self.config.numeric_features:
            if feat in X.columns:
                scaler = NumericScaler(method='standardize')
                scaler.fit(X[[feat]].values)
                self.scalers[feat] = scaler
        
        # Fit encoders for categorical features
        for feat in self.config.categorical_features:
            if feat in X.columns:
                unique_vals = X[feat].dropna().unique()
                self.encoders[feat] = {
                    val: idx for idx, val in enumerate(unique_vals)
                }
                # Add unknown value
                self.encoders[feat]['__unknown__'] = len(self.encoders[feat])
        
        self.is_fitted = True
        return self
    
    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Transform data using fitted parameters.
        
        Args:
            X: DataFrame with raw features
        
        Returns:
            DataFrame with transformed features
        """
        if not self.is_fitted:
            raise ValueError("Transformer must be fitted before transform")
        
        X_transformed = X.copy()
        
        # Scale numeric features
        for feat in self.config.numeric_features:
            if feat in X_transformed.columns:
                X_transformed[feat] = self.scalers[feat].transform(
                    X_transformed[[feat]].values
                )
        
        # Encode categorical features
        for feat in self.config.categorical_features:
            if feat in X_transformed.columns:
                encoder = self.encoders[feat]
                X_transformed[feat] = X_transformed[feat].apply(
                    lambda x: encoder.get(x, encoder.get('__unknown__', -1))
                )
        
        # Compute rolling statistics
        for window in self.config.rolling_windows:
            for feat in self.config.numeric_features:
                if feat in X_transformed.columns:
                    X_transformed[f'{feat}_rolling_mean_{window}'] = (
                        X_transformed[feat].rolling(window).mean()
                    )
                    X_transformed[f'{feat}_rolling_std_{window}'] = (
                        X_transformed[feat].rolling(window).std()
                    )
        
        # Fill NaN values introduced by rolling windows
        X_transformed = X_transformed.bfill()
        X_transformed = X_transformed.fillna(0)
        
        return X_transformed
    
    def fit_transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Fit and transform in one step."""
        return self.fit(X).transform(X)
    
    def get_feature_hash(self) -> str:
        """Get deterministic hash of feature configuration.
        
        Returns:
            SHA256 hash of feature config
        """
        config_str = json.dumps(
            self.config.to_dict(),
            sort_keys=True
        )
        return hashlib.sha256(config_str.encode()).hexdigest()
    
    def save(self, filepath: str) -> None:
        """Save fitted transformer to disk.
        
        Args:
            filepath: Path to save to (pickle format)
        """
        with open(filepath, 'wb') as f:
            pickle.dump(self, f)
    
    @classmethod
    def load(cls, filepath: str) -> 'FeatureTransformer':
        """Load fitted transformer from disk.
        
        Args:
            filepath: Path to load from
        
        Returns:
            Loaded transformer
        """
        with open(filepath, 'rb') as f:
            return pickle.load(f)


class RollingWindowBuilder:
    """Computes rolling window features.
    
    Adds rolling mean, std, min, max for each window size.
    """
    
    def __init__(self, windows: List[int] = None):
        """Initialize window builder.
        
        Args:
            windows: Window sizes to compute (default: [5, 20, 60])
        """
        self.windows = windows or [5, 20, 60]
    
    def build(self, X: pd.DataFrame, feature_columns: List[str]) -> pd.DataFrame:
        """Build rolling features.
        
        Args:
            X: Input DataFrame
            feature_columns: Columns to compute rolling stats for
        
        Returns:
            DataFrame with additional rolling columns
        """
        X_rolled = X.copy()
        
        for window in self.windows:
            for col in feature_columns:
                if col in X_rolled.columns:
                    X_rolled[f'{col}_roll_mean_{window}'] = (
                        X_rolled[col].rolling(window).mean()
                    )
                    X_rolled[f'{col}_roll_std_{window}'] = (
                        X_rolled[col].rolling(window).std()
                    )
                    X_rolled[f'{col}_roll_min_{window}'] = (
                        X_rolled[col].rolling(window).min()
                    )
                    X_rolled[f'{col}_roll_max_{window}'] = (
                        X_rolled[col].rolling(window).max()
                    )
        
        return X_rolled
