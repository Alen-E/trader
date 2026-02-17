"""
Production feature engineering engine.

Computes 40+ crypto-specific indicators:
- Trend (EMA, MACD, price position)
- Momentum (RSI, Stochastic RSI, ROC)
- Volatility (ATR, Bollinger Bands, HV)
- Volume (Volume MA, OBV, VWAP)
- Price Action (returns, wicks, support/resistance)

All operations are vectorized.
No look-ahead bias.
Deterministic output.
"""

import pandas as pd
import numpy as np
import logging
from typing import Tuple
from app.config import FeatureConfig
from app.quality import DataQualityChecker

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """
    Vectorized feature engineering for crypto OHLCV data.
    
    Produces clean, production-ready features for:
    - Backtesting
    - Live trading (via incremental updater)
    - ML model training
    """
    
    def __init__(self, config: FeatureConfig):
        """
        Initialize feature engineer.
        
        Args:
            config: Feature engineering configuration
        """
        self.config = config
        self.quality_checker = DataQualityChecker(config)
    
    def add_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
        """
        Compute all features for input OHLCV data.
        
        Args:
            df: Input DataFrame with columns:
                [open_time, open, high, low, close, volume]
        
        Returns:
            Tuple of:
            - DataFrame with features (NaN-free beyond warm-up)
            - Metadata dict with stats
        
        Raises:
            ValueError: If data validation fails
        """
        try:
            # Validate and prepare data
            df = df.copy()
            self._validate_input(df)
            
            initial_rows = len(df)
            
            # Run data quality checks
            quality_issues = self.quality_checker.check(df)
            
            # Sort and deduplicate (by timestamp)
            df = df.sort_values("open_time").reset_index(drop=True)
            df = df.drop_duplicates(subset=["open_time"], keep="first")
            
            # ================== PRICE RETURNS ==================
            df["return"] = df["close"].pct_change()
            df["log_return"] = np.log(df["close"] / df["close"].shift(1))
            
            # ================== TREND INDICATORS ==================
            # EMAs
            for period in self.config.ema_periods:
                df[f"ema_{period}"] = df["close"].ewm(
                    span=period,
                    adjust=False
                ).mean()
            
            # EMA crosses (trend signals)
            df["ema_8_above_21"] = (df["ema_8"] > df["ema_21"]).astype(int)
            df["ema_21_above_50"] = (df["ema_21"] > df["ema_50"]).astype(int)
            df["ema_50_above_200"] = (df["ema_50"] > df["ema_200"]).astype(int)
            
            # Price vs EMA 200 (strong trend indicator)
            df["price_above_ema_200"] = (df["close"] > df["ema_200"]).astype(int)
            
            # EMA-based spreads (trend strength)
            df["ema_8_21_spread"] = df["ema_8"] - df["ema_21"]
            df["ema_21_50_spread"] = df["ema_21"] - df["ema_50"]
            df["ema_50_200_spread"] = df["ema_50"] - df["ema_200"]
            
            # ================== MOMENTUM INDICATORS ==================
            # RSI (Relative Strength Index)
            df["rsi"] = self._compute_rsi(df["close"], self.config.rsi_period)
            
            # Stochastic RSI
            df["stoch_rsi"], df["stoch_rsi_k"], df["stoch_rsi_d"] = \
                self._compute_stochastic_rsi(
                    df["close"],
                    self.config.stoch_rsi_period,
                    self.config.stoch_rsi_k_period,
                    self.config.stoch_rsi_d_period
                )
            
            # Rate of Change
            df["roc"] = ((df["close"] - df["close"].shift(self.config.roc_period))
                         / df["close"].shift(self.config.roc_period) * 100)
            
            # MACD (Moving Average Convergence Divergence)
            df["macd"], df["macd_signal"], df["macd_histogram"] = \
                self._compute_macd(
                    df["close"],
                    self.config.macd_fast,
                    self.config.macd_slow,
                    self.config.macd_signal
                )
            
            # ================== VOLATILITY INDICATORS ==================
            # ATR (Average True Range)
            df["atr"], df["atr_pct"] = self._compute_atr(
                df,
                self.config.atr_period
            )
            
            # Bollinger Bands
            df["bb_middle"], df["bb_upper"], df["bb_lower"], \
            df["bb_width"], df["bb_position"] = self._compute_bollinger_bands(
                df["close"],
                self.config.bollinger_period,
                self.config.bollinger_std
            )
            
            # Historical Volatility (annualized)
            df["hist_volatility"] = self._compute_historical_volatility(
                df["close"],
                self.config.hist_vol_period
            )
            
            # ================== VOLUME INDICATORS ==================
            # Volume MA and ratio
            df["volume_ma"] = df["volume"].rolling(
                self.config.volume_ma_period
            ).mean()
            df["volume_ratio"] = df["volume"] / df["volume_ma"]
            
            # OBV (On-Balance Volume)
            df["obv"] = self._compute_obv(df)
            df["obv_ma"] = df["obv"].rolling(self.config.obv_ma_period).mean()
            
            # VWAP (Volume-Weighted Average Price)
            df["vwap"] = self._compute_vwap(df)
            df["price_vs_vwap"] = df["close"] - df["vwap"]
            
            # ================== PRICE ACTION ==================
            # Candle body and wicks
            df["body_size"] = (df["close"] - df["open"]).abs()
            df["upper_wick"] = df["high"] - df[["open", "close"]].max(axis=1)
            df["lower_wick"] = df[["open", "close"]].min(axis=1) - df["low"]
            df["wick_ratio"] = (df["upper_wick"] + df["lower_wick"]) / df["body_size"].replace(0, 1)
            
            # Range and range %
            df["range"] = df["high"] - df["low"]
            df["range_pct"] = df["range"] / df["close"] * 100
            
            # Support and Resistance
            df["support"] = df["low"].rolling(
                self.config.support_resistance_period
            ).min()
            df["resistance"] = df["high"].rolling(
                self.config.support_resistance_period
            ).max()
            
            # Distance to support/resistance
            df["distance_to_support"] = (df["close"] - df["support"]) / df["support"] * 100
            df["distance_to_resistance"] = (df["resistance"] - df["close"]) / df["close"] * 100
            
            # ================== CLEAN UP ==================
            # Drop NaN rows (warm-up period)
            warm_up_rows = initial_rows - len(df.dropna())
            df = df.dropna().reset_index(drop=True)
            
            if len(df) == 0:
                raise ValueError("No rows remaining after warm-up period")
            
            # ================== LOGGING ==================
            logger.info(
                "Features generated: input_rows=%d output_rows=%d "
                "warm_up_dropped=%d quality_issues=%d features=%d",
                initial_rows,
                len(df),
                warm_up_rows,
                sum(quality_issues.values()) - quality_issues.get("total_rows", 0),
                len(df.columns)
            )
            
            metadata = {
                "input_rows": initial_rows,
                "output_rows": len(df),
                "warm_up_dropped": warm_up_rows,
                "feature_count": len(df.columns),
                "feature_version": self.config.feature_version,
                "quality_issues": quality_issues,
            }
            
            return df, metadata
        
        except Exception as e:
            logger.exception("Feature engineering failed: %s", str(e))
            raise
    
    def _validate_input(self, df: pd.DataFrame) -> None:
        """
        Validate input OHLCV data.
        
        Raises:
            ValueError: If data is invalid
        """
        required = {"open", "high", "low", "close", "volume", "open_time"}
        
        if not required.issubset(df.columns):
            missing = required - set(df.columns)
            raise ValueError(f"Missing required columns: {missing}")
        
        if len(df) < self.config.min_rows:
            raise ValueError(
                f"Insufficient data: {len(df)} < {self.config.min_rows} minimum"
            )
        
        # Validate data types
        numeric_cols = ["open", "high", "low", "close", "volume"]
        for col in numeric_cols:
            if not pd.api.types.is_numeric_dtype(df[col]):
                raise ValueError(f"Column {col} must be numeric")
    
    @staticmethod
    def _compute_rsi(close: pd.Series, period: int) -> pd.Series:
        """
        Compute Relative Strength Index.
        
        Args:
            close: Close prices
            period: RSI period
        
        Returns:
            RSI values [0, 100]
        """
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(window=period).mean()
        loss = -delta.clip(upper=0).rolling(window=period).mean()
        
        # Avoid division by zero
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def _compute_stochastic_rsi(
        close: pd.Series,
        period: int,
        k_period: int,
        d_period: int
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Compute Stochastic RSI with K and D lines.
        
        Args:
            close: Close prices
            period: RSI period
            k_period: K smoothing period
            d_period: D smoothing period
        
        Returns:
            Tuple of (stoch_rsi, k_line, d_line)
        """
        rsi = FeatureEngineer._compute_rsi(close, period)
        
        # Normalize RSI to [0, 100]
        rsi_min = rsi.rolling(period).min()
        rsi_max = rsi.rolling(period).max()
        
        # Avoid division by zero
        denom = (rsi_max - rsi_min).replace(0, 1)
        stoch_rsi = ((rsi - rsi_min) / denom * 100)
        
        # K and D lines
        k_line = stoch_rsi.rolling(k_period).mean()
        d_line = k_line.rolling(d_period).mean()
        
        return stoch_rsi, k_line, d_line
    
    @staticmethod
    def _compute_macd(
        close: pd.Series,
        fast: int,
        slow: int,
        signal: int
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Compute MACD (Moving Average Convergence Divergence).
        
        Args:
            close: Close prices
            fast: Fast EMA period (typically 12)
            slow: Slow EMA period (typically 26)
            signal: Signal line EMA period (typically 9)
        
        Returns:
            Tuple of (macd, signal_line, histogram)
        """
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        
        macd = ema_fast - ema_slow
        macd_signal = macd.ewm(span=signal, adjust=False).mean()
        macd_histogram = macd - macd_signal
        
        return macd, macd_signal, macd_histogram
    
    @staticmethod
    def _compute_atr(df: pd.DataFrame, period: int) -> Tuple[pd.Series, pd.Series]:
        """
        Compute Average True Range and ATR percentage.
        
        Args:
            df: DataFrame with OHLC data
            period: ATR period
        
        Returns:
            Tuple of (atr, atr_pct)
        """
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift()).abs()
        low_close = (df["low"] - df["close"].shift()).abs()
        
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        atr_pct = atr / df["close"] * 100
        
        return atr, atr_pct
    
    @staticmethod
    def _compute_bollinger_bands(
        close: pd.Series,
        period: int,
        std_dev: float
    ) -> Tuple[pd.Series, pd.Series, pd.Series, pd.Series, pd.Series]:
        """
        Compute Bollinger Bands.
        
        Args:
            close: Close prices
            period: MA period
            std_dev: Number of standard deviations
        
        Returns:
            Tuple of (middle, upper, lower, width, position)
            where position is 0-100 (0 at lower, 100 at upper)
        """
        middle = close.rolling(period).mean()
        std = close.rolling(period).std()
        
        upper = middle + std_dev * std
        lower = middle - std_dev * std
        width = (upper - lower) / middle * 100
        
        # Bollinger Band position [0, 100]
        band_range = upper - lower
        position = ((close - lower) / band_range * 100).clip(0, 100)
        
        return middle, upper, lower, width, position
    
    @staticmethod
    def _compute_historical_volatility(close: pd.Series, period: int) -> pd.Series:
        """
        Compute annualized historical volatility from log returns.
        
        Args:
            close: Close prices
            period: Rolling window (typically 30 days)
        
        Returns:
            Annualized volatility as percentage
        """
        log_returns = np.log(close / close.shift(1))
        vol = log_returns.rolling(period).std()
        
        # Annualize (assume 365 days/year for crypto)
        annualized_vol = vol * np.sqrt(365) * 100
        
        return annualized_vol
    
    @staticmethod
    def _compute_obv(df: pd.DataFrame) -> pd.Series:
        """
        Compute On-Balance Volume.
        
        Args:
            df: DataFrame with close and volume
        
        Returns:
            OBV series
        """
        obv = pd.Series(0.0, index=df.index)
        obv.iloc[0] = df["volume"].iloc[0]
        
        for i in range(1, len(df)):
            if df["close"].iloc[i] > df["close"].iloc[i-1]:
                obv.iloc[i] = obv.iloc[i-1] + df["volume"].iloc[i]
            elif df["close"].iloc[i] < df["close"].iloc[i-1]:
                obv.iloc[i] = obv.iloc[i-1] - df["volume"].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]
        
        return obv
    
    @staticmethod
    def _compute_vwap(df: pd.DataFrame) -> pd.Series:
        """
        Compute Volume-Weighted Average Price.
        
        Args:
            df: DataFrame with OHLCV
        
        Returns:
            VWAP series
        """
        typical_price = (df["high"] + df["low"] + df["close"]) / 3
        vwap = (typical_price * df["volume"]).cumsum() / df["volume"].cumsum()
        
        return vwap
