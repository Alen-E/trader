"""
Feature encoders for categorical and regime data.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd


class RegimeEncoder:
    """Encodes market regimes.
    
    Maps regime strings to integer codes.
    Handles unknown regimes gracefully.
    """
    
    # Predefined regime classes
    REGIME_CLASSES = {
        'uptrend': 0,
        'downtrend': 1,
        'sideways': 2,
        'volatile': 3,
        'unknown': 4,
    }
    
    def __init__(self, custom_regimes: Optional[Dict[str, int]] = None):
        """Initialize encoder.
        
        Args:
            custom_regimes: Optional custom regime mapping
        """
        self.regime_map = custom_regimes or self.REGIME_CLASSES.copy()
        self.inverse_map = {v: k for k, v in self.regime_map.items()}
    
    def encode(self, regimes: List[str]) -> np.ndarray:
        """Encode regime strings to integers.
        
        Args:
            regimes: List of regime strings
        
        Returns:
            Array of integer codes
        """
        encoded = []
        for r in regimes:
            if r in self.regime_map:
                encoded.append(self.regime_map[r])
            else:
                # Unknown regime -> use 'unknown' code
                encoded.append(self.regime_map.get('unknown', 4))
        
        return np.array(encoded, dtype=np.int32)
    
    def decode(self, codes: np.ndarray) -> List[str]:
        """Decode integer codes back to regime strings.
        
        Args:
            codes: Array of integer codes
        
        Returns:
            List of regime strings
        """
        return [self.inverse_map.get(int(c), 'unknown') for c in codes]
    
    def get_one_hot(self, regimes: List[str]) -> np.ndarray:
        """Create one-hot encoding of regimes.
        
        Args:
            regimes: List of regime strings
        
        Returns:
            One-hot encoded array (n_samples, n_regimes)
        """
        encoded = self.encode(regimes)
        n_samples = len(encoded)
        n_regimes = len(self.regime_map)
        
        one_hot = np.zeros((n_samples, n_regimes), dtype=np.int32)
        for i, code in enumerate(encoded):
            if code >= 0:  # Skip invalid codes
                one_hot[i, code] = 1
        
        return one_hot


class StrategyContextEncoder:
    """Encodes strategy context information.
    
    Useful for strategy-specific model training.
    """
    
    def __init__(self):
        """Initialize encoder."""
        self.strategy_map: Dict[str, int] = {}
        self.symbol_map: Dict[str, int] = {}
    
    def fit(self, strategies: List[str], symbols: List[str]) -> 'StrategyContextEncoder':
        """Fit encoder on unique strategies and symbols.
        
        Args:
            strategies: List of strategy names
            symbols: List of symbol names
        
        Returns:
            self
        """
        unique_strategies = sorted(set(strategies))
        unique_symbols = sorted(set(symbols))
        
        self.strategy_map = {s: i for i, s in enumerate(unique_strategies)}
        self.symbol_map = {s: i for i, s in enumerate(unique_symbols)}
        
        return self
    
    def encode_strategy(self, strategy: str) -> int:
        """Encode single strategy.
        
        Args:
            strategy: Strategy name
        
        Returns:
            Integer code
        """
        return self.strategy_map.get(strategy, -1)
    
    def encode_symbol(self, symbol: str) -> int:
        """Encode single symbol.
        
        Args:
            symbol: Symbol name
        
        Returns:
            Integer code
        """
        return self.symbol_map.get(symbol, -1)
    
    def encode_batch(
        self,
        strategies: List[str],
        symbols: List[str]
    ) -> np.ndarray:
        """Encode batch of (strategy, symbol) pairs.
        
        Args:
            strategies: List of strategy names
            symbols: List of symbol names
        
        Returns:
            Array of shape (n, 2) with encoded values
        """
        n = len(strategies)
        encoded = np.zeros((n, 2), dtype=np.int32)
        
        for i in range(n):
            encoded[i, 0] = self.encode_strategy(strategies[i])
            encoded[i, 1] = self.encode_symbol(symbols[i])
        
        return encoded


class CategoricalEncoder:
    """Generic categorical encoder with fit/transform.
    
    Handles unknown categories gracefully.
    """
    
    def __init__(self, handle_unknown: str = 'use_encoded_value'):
        """Initialize encoder.
        
        Args:
            handle_unknown: How to handle unknown categories
                - 'use_encoded_value': Encode as -1
                - 'error': Raise error
                - 'random': Random existing value
        """
        self.handle_unknown = handle_unknown
        self.categories_: Dict[str, Dict[str, int]] = {}
    
    def fit(self, X: pd.DataFrame, columns: List[str]) -> 'CategoricalEncoder':
        """Fit encoder on data.
        
        Args:
            X: Input DataFrame
            columns: Columns to encode
        
        Returns:
            self
        """
        for col in columns:
            unique_vals = sorted(X[col].dropna().unique())
            self.categories_[col] = {
                val: idx for idx, val in enumerate(unique_vals)
            }
        
        return self
    
    def transform(self, X: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
        """Transform data.
        
        Args:
            X: Input DataFrame
            columns: Columns to encode
        
        Returns:
            Transformed DataFrame
        """
        X_transformed = X.copy()
        
        for col in columns:
            if col not in self.categories_:
                raise ValueError(f"Column {col} not fitted")
            
            mapping = self.categories_[col]
            
            def map_func(x):
                if pd.isna(x):
                    return -1
                if x in mapping:
                    return mapping[x]
                elif self.handle_unknown == 'use_encoded_value':
                    return -1
                elif self.handle_unknown == 'error':
                    raise ValueError(f"Unknown category: {x}")
                else:
                    # Random existing value
                    return np.random.choice(list(mapping.values()))
            
            X_transformed[col] = X_transformed[col].apply(map_func)
        
        return X_transformed
    
    def fit_transform(self, X: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
        """Fit and transform in one step."""
        return self.fit(X, columns).transform(X, columns)
