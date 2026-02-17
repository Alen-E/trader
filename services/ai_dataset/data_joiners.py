"""
Data Joiners - Deterministic time-aligned joins for multi-source data.
Joins market bars, indicators, signals, outcomes, and regime labels.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import numpy as np


class TimeAlignedJoinError(Exception):
    """Exception for join errors."""
    pass


class DeterministicJoiner:
    """
    Deterministic time-aligned joiner for trading data.
    Ensures reproducible joins based on timestamp alignment strategies.
    """
    
    def __init__(self, join_method: str = "nearest", tolerance_seconds: int = 60):
        """
        Initialize joiner.
        
        Args:
            join_method: 'nearest', 'forward_fill', 'backward_fill', 'exact'
            tolerance_seconds: Max seconds difference for join
        """
        self.join_method = join_method
        self.tolerance = pd.Timedelta(seconds=tolerance_seconds)
    
    def join_market_bars(
        self,
        bars_df: pd.DataFrame,
        market_data_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Join market bars with additional market data.
        
        Args:
            bars_df: DataFrame with OHLCV bars (must have 'timestamp')
            market_data_df: DataFrame with market data (must have 'timestamp')
        
        Returns:
            Merged DataFrame with all market features
        """
        if bars_df.empty or market_data_df.empty:
            raise TimeAlignedJoinError("Empty DataFrames")
        
        # Ensure timestamps are datetime
        bars_df = bars_df.copy()
        market_data_df = market_data_df.copy()
        bars_df['timestamp'] = pd.to_datetime(bars_df['timestamp'])
        market_data_df['timestamp'] = pd.to_datetime(market_data_df['timestamp'])
        
        # Sort by timestamp
        bars_df = bars_df.sort_values('timestamp')
        market_data_df = market_data_df.sort_values('timestamp')
        
        # Perform merge based on join method
        if self.join_method == "exact":
            result = pd.merge(bars_df, market_data_df, on='timestamp', how='left')
        else:
            # Merge on nearest timestamp within tolerance
            result = pd.merge_asof(
                bars_df,
                market_data_df,
                on='timestamp',
                direction='nearest',
                tolerance=self.tolerance,
            )
        
        return result
    
    def join_indicators(
        self,
        base_df: pd.DataFrame,
        indicators_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Join indicator snapshots with base data."""
        if base_df.empty or indicators_df.empty:
            return base_df
        
        base_df = base_df.copy()
        indicators_df = indicators_df.copy()
        base_df['timestamp'] = pd.to_datetime(base_df['timestamp'])
        indicators_df['timestamp'] = pd.to_datetime(indicators_df['timestamp'])
        
        # Merge on nearest timestamp
        result = pd.merge_asof(
            base_df.sort_values('timestamp'),
            indicators_df.sort_values('timestamp'),
            on='timestamp',
            suffixes=('', '_ind'),
            direction='backward',
            tolerance=self.tolerance,
        )
        
        return result
    
    def join_strategy_signals(
        self,
        base_df: pd.DataFrame,
        signals_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Join strategy signals with base data."""
        if base_df.empty or signals_df.empty:
            return base_df
        
        base_df = base_df.copy()
        signals_df = signals_df.copy()
        base_df['timestamp'] = pd.to_datetime(base_df['timestamp'])
        signals_df['timestamp'] = pd.to_datetime(signals_df['timestamp'])
        
        # Merge signals (can have multiple)
        result = pd.merge_asof(
            base_df.sort_values('timestamp'),
            signals_df.sort_values('timestamp'),
            on='timestamp',
            suffixes=('', '_sig'),
            direction='backward',
            tolerance=self.tolerance,
        )
        
        return result
    
    def join_trade_outcomes(
        self,
        base_df: pd.DataFrame,
        outcomes_df: pd.DataFrame,
        lookahead_periods: int = 5,
    ) -> pd.DataFrame:
        """
        Join trade outcomes using lookahead.
        
        Args:
            base_df: Base DataFrame with features
            outcomes_df: DataFrame with outcomes and returns
            lookahead_periods: Number of bars ahead to look for outcome
        
        Returns:
            DataFrame with trade outcomes joined forward-looking
        """
        if base_df.empty or outcomes_df.empty:
            return base_df
        
        base_df = base_df.copy()
        outcomes_df = outcomes_df.copy()
        base_df['timestamp'] = pd.to_datetime(base_df['timestamp'])
        outcomes_df['timestamp'] = pd.to_datetime(outcomes_df['timestamp'])
        
        # Lookahead join - find outcomes in future
        result = pd.merge_asof(
            base_df.sort_values('timestamp'),
            outcomes_df.sort_values('timestamp'),
            on='timestamp',
            suffixes=('', '_outcome'),
            direction='forward',
            tolerance=self.tolerance,
        )
        
        return result
    
    def join_market_regime(
        self,
        base_df: pd.DataFrame,
        regime_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Join market regime labels with base data."""
        if base_df.empty or regime_df.empty:
            return base_df
        
        base_df = base_df.copy()
        regime_df = regime_df.copy()
        base_df['timestamp'] = pd.to_datetime(base_df['timestamp'])
        regime_df['timestamp'] = pd.to_datetime(regime_df['timestamp'])
        
        # Merge regime (use most recent regime state)
        result = pd.merge_asof(
            base_df.sort_values('timestamp'),
            regime_df.sort_values('timestamp'),
            on='timestamp',
            suffixes=('', '_regime'),
            direction='backward',
        )
        
        return result
    
    def join_all(
        self,
        bars_df: pd.DataFrame,
        indicators_df: Optional[pd.DataFrame] = None,
        signals_df: Optional[pd.DataFrame] = None,
        outcomes_df: Optional[pd.DataFrame] = None,
        regime_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """
        Join all data sources in correct order.
        
        Args:
            bars_df: Base market bars
            indicators_df: Indicator snapshots
            signals_df: Strategy signals
            outcomes_df: Trade outcomes
            regime_df: Market regime labels
        
        Returns:
            Fully joined DataFrame
        """
        # Start with bars
        result = bars_df.copy()
        
        # Add indicators
        if indicators_df is not None and not indicators_df.empty:
            result = self.join_indicators(result, indicators_df)
        
        # Add signals
        if signals_df is not None and not signals_df.empty:
            result = self.join_strategy_signals(result, signals_df)
        
        # Add outcomes (lookahead)
        if outcomes_df is not None and not outcomes_df.empty:
            result = self.join_trade_outcomes(result, outcomes_df)
        
        # Add regime
        if regime_df is not None and not regime_df.empty:
            result = self.join_market_regime(result, regime_df)
        
        return result


class SymbolAwareJoiner(DeterministicJoiner):
    """Joiner that handles multiple symbols."""
    
    def join_by_symbol(
        self,
        bars_dict: Dict[str, pd.DataFrame],
        indicators_dict: Optional[Dict[str, pd.DataFrame]] = None,
        signals_dict: Optional[Dict[str, pd.DataFrame]] = None,
        outcomes_dict: Optional[Dict[str, pd.DataFrame]] = None,
        regime_dict: Optional[Dict[str, pd.DataFrame]] = None,
    ) -> Dict[str, pd.DataFrame]:
        """
        Join data separately for each symbol.
        
        Args:
            bars_dict: Dict of symbol -> bars DataFrame
            indicators_dict: Dict of symbol -> indicators DataFrame
            signals_dict: Dict of symbol -> signals DataFrame
            outcomes_dict: Dict of symbol -> outcomes DataFrame
            regime_dict: Dict of symbol -> regime DataFrame
        
        Returns:
            Dict of symbol -> joined DataFrame
        """
        results = {}
        
        for symbol, bars in bars_dict.items():
            indicators = indicators_dict.get(symbol) if indicators_dict else None
            signals = signals_dict.get(symbol) if signals_dict else None
            outcomes = outcomes_dict.get(symbol) if outcomes_dict else None
            regime = regime_dict.get(symbol) if regime_dict else None
            
            results[symbol] = self.join_all(
                bars,
                indicators,
                signals,
                outcomes,
                regime,
            )
        
        return results


class RollingWindowJoiner(DeterministicJoiner):
    """Joiner that uses rolling windows for time-series context."""
    
    def __init__(
        self,
        join_method: str = "nearest",
        tolerance_seconds: int = 60,
        lookback_periods: int = 20,
    ):
        """Initialize with lookback window."""
        super().__init__(join_method, tolerance_seconds)
        self.lookback_periods = lookback_periods
    
    def add_lookback_context(
        self,
        df: pd.DataFrame,
        lookback_columns: List[str],
    ) -> pd.DataFrame:
        """
        Add rolling window statistics for specified columns.
        
        Args:
            df: DataFrame with time series data
            lookback_columns: Columns to compute rolling stats for
        
        Returns:
            DataFrame with added rolling window features
        """
        result = df.copy()
        
        for col in lookback_columns:
            if col in result.columns:
                # Add rolling statistics
                result[f"{col}_sma"] = result[col].rolling(
                    window=self.lookback_periods,
                    min_periods=1
                ).mean()
                result[f"{col}_std"] = result[col].rolling(
                    window=self.lookback_periods,
                    min_periods=1
                ).std()
                result[f"{col}_min"] = result[col].rolling(
                    window=self.lookback_periods,
                    min_periods=1
                ).min()
                result[f"{col}_max"] = result[col].rolling(
                    window=self.lookback_periods,
                    min_periods=1
                ).max()
        
        return result
