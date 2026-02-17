"""
Incremental feature updates for live trading.

O(1) updates when new candles arrive.
Maintains rolling state for efficient computation.
Suitable for real-time feature generation.
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Optional
from app.config import FeatureConfig

logger = logging.getLogger(__name__)


class IncrementalFeatureUpdater:
    """
    Maintains rolling state for O(1) feature updates.
    
    When a new candle arrives, updates all indicators
    using the previous state without full recomputation.
    
    Essential for live trading and real-time applications.
    """
    
    def __init__(self, config: FeatureConfig, warmup_df: pd.DataFrame):
        """
        Initialize with warmup data.
        
        Args:
            config: Feature configuration
            warmup_df: Initial DataFrame with all indicators computed
                      (minimum 50 rows for incremental updates)
        
        Raises:
            ValueError: If warmup data insufficient
        """
        self.config = config
        
        # Need at least 50 rows for reasonable state estimation
        if len(warmup_df) < 50:
            raise ValueError(
                f"Warmup data must have at least 50 rows, got {len(warmup_df)}"
            )
        
        # Store last row with all state needed for incremental updates
        self.last_row = warmup_df.iloc[-1].copy()
        self.last_close = warmup_df["close"].iloc[-1]
        
        # Initialize EMA state (multiplier for each period)
        self.ema_state = {}
        for period in config.ema_periods:
            self.ema_state[period] = warmup_df[f"ema_{period}"].iloc[-1]
        
        # Initialize ATR state
        self.atr_state = warmup_df["atr"].iloc[-1] if "atr" in warmup_df.columns else None
        
        # Store last 20 candles for rolling window calculations
        self.recent_data = warmup_df.tail(max(config.support_resistance_period, 
                                              config.bollinger_period,
                                              config.volume_ma_period)).copy()
        
        logger.info(
            "Incremental updater initialized with %d warmup rows",
            len(warmup_df)
        )
    
    def update(self, new_candle: Dict) -> Dict:
        """
        Update features for a new candle.
        
        Args:
            new_candle: New OHLCV candle as dict with keys:
                       [open_time, open, high, low, close, volume]
        
        Returns:
            Dictionary with all computed features for the new candle
        
        Raises:
            ValueError: If candle data invalid
        """
        try:
            # Validate new candle
            self._validate_candle(new_candle)
            
            # Update rolling data
            new_row = pd.Series(new_candle).to_dict()
            self.recent_data = pd.concat([
                self.recent_data,
                pd.DataFrame([new_row])
            ], ignore_index=True).tail(
                max(self.config.support_resistance_period,
                    self.config.bollinger_period,
                    self.config.volume_ma_period)
            ).reset_index(drop=True)
            
            # ===================== PRICE RETURNS =====================
            new_row["return"] = (new_candle["close"] - self.last_close) / self.last_close
            new_row["log_return"] = np.log(new_candle["close"] / self.last_close)
            
            # ===================== TREND INDICATORS =====================
            # Update EMAs incrementally
            for period in self.config.ema_periods:
                alpha = 2 / (period + 1)
                new_ema = alpha * new_candle["close"] + (1 - alpha) * self.ema_state[period]
                new_row[f"ema_{period}"] = new_ema
                self.ema_state[period] = new_ema
            
            # EMA crosses
            new_row["ema_8_above_21"] = int(new_row["ema_8"] > new_row["ema_21"])
            new_row["ema_21_above_50"] = int(new_row["ema_21"] > new_row["ema_50"])
            new_row["ema_50_above_200"] = int(new_row["ema_50"] > new_row["ema_200"])
            
            new_row["price_above_ema_200"] = int(new_candle["close"] > new_row["ema_200"])
            
            # EMA spreads
            new_row["ema_8_21_spread"] = new_row["ema_8"] - new_row["ema_21"]
            new_row["ema_21_50_spread"] = new_row["ema_21"] - new_row["ema_50"]
            new_row["ema_50_200_spread"] = new_row["ema_50"] - new_row["ema_200"]
            
            # ===================== MOMENTUM INDICATORS =====================
            # RSI (simplified - would need rolling gains/losses for full accuracy)
            # For now, compute from recent data
            if len(self.recent_data) >= self.config.rsi_period:
                new_row["rsi"] = self._compute_rsi_incremental(new_candle["close"])
            
            # ROC
            if len(self.recent_data) > self.config.roc_period:
                old_close = self.recent_data["close"].iloc[-self.config.roc_period-1]
                new_row["roc"] = ((new_candle["close"] - old_close) / old_close * 100)
            
            # ===================== VOLATILITY INDICATORS =====================
            # ATR (simplified)
            if len(self.recent_data) > 1:
                new_row["atr"], new_row["atr_pct"] = self._compute_atr_incremental(new_candle)
            
            # Bollinger Bands from recent data
            if len(self.recent_data) >= self.config.bollinger_period:
                bb_result = self._compute_bb_incremental(new_candle["close"])
                new_row.update(bb_result)
            
            # ===================== VOLUME INDICATORS =====================
            # Volume MA ratio
            if len(self.recent_data) >= self.config.volume_ma_period:
                vol_ma = self.recent_data["volume"].tail(self.config.volume_ma_period).mean()
                new_row["volume_ma"] = vol_ma
                new_row["volume_ratio"] = new_candle["volume"] / vol_ma
            
            # ===================== PRICE ACTION =====================
            new_row["body_size"] = abs(new_candle["close"] - new_candle["open"])
            new_row["upper_wick"] = new_candle["high"] - max(new_candle["open"], new_candle["close"])
            new_row["lower_wick"] = min(new_candle["open"], new_candle["close"]) - new_candle["low"]
            new_row["wick_ratio"] = (new_row["upper_wick"] + new_row["lower_wick"]) / max(new_row["body_size"], 1e-10)
            
            new_row["range"] = new_candle["high"] - new_candle["low"]
            new_row["range_pct"] = new_row["range"] / new_candle["close"] * 100
            
            # Support/Resistance
            if len(self.recent_data) >= self.config.support_resistance_period:
                new_row["support"] = self.recent_data["low"].min()
                new_row["resistance"] = self.recent_data["high"].max()
                new_row["distance_to_support"] = (new_candle["close"] - new_row["support"]) / new_row["support"] * 100
                new_row["distance_to_resistance"] = (new_row["resistance"] - new_candle["close"]) / new_candle["close"] * 100
            
            self.last_row = new_row
            self.last_close = new_candle["close"]
            
            logger.debug("Updated features for candle: %s", new_candle.get("open_time"))
            
            return new_row
        
        except Exception as e:
            logger.exception("Incremental update failed: %s", str(e))
            raise
    
    def _validate_candle(self, candle: Dict) -> None:
        """
        Validate candle data.
        
        Raises:
            ValueError: If candle invalid
        """
        required = ["open", "high", "low", "close", "volume", "open_time"]
        
        if not all(k in candle for k in required):
            missing = [k for k in required if k not in candle]
            raise ValueError(f"Missing candle fields: {missing}")
        
        if candle["close"] <= 0 or candle["volume"] < 0:
            raise ValueError("Invalid price or volume in candle")
    
    def _compute_rsi_incremental(self, current_close: float) -> float:
        """
        Compute RSI from recent data.
        
        For true incremental RSI, we'd maintain rolling gains/losses.
        This version recomputes from recent window.
        
        Args:
            current_close: Current close price
        
        Returns:
            RSI value [0, 100]
        """
        closes = self.recent_data["close"].values
        
        if len(closes) < 2:
            return 50.0
        
        deltas = np.diff(closes)
        seed = deltas[:self.config.rsi_period + 1]
        
        up = seed[seed >= 0].sum() / self.config.rsi_period
        down = -seed[seed < 0].sum() / self.config.rsi_period
        
        for d in deltas[self.config.rsi_period + 1:]:
            if d >= 0:
                up = (up * (self.config.rsi_period - 1) + d) / self.config.rsi_period
                down = (down * (self.config.rsi_period - 1)) / self.config.rsi_period
            else:
                up = (up * (self.config.rsi_period - 1)) / self.config.rsi_period
                down = (down * (self.config.rsi_period - 1) - d) / self.config.rsi_period
        
        rs = up / (down + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        
        return float(rsi)
    
    def _compute_atr_incremental(self, candle: Dict) -> tuple:
        """
        Compute ATR from recent data.
        
        Args:
            candle: Current candle
        
        Returns:
            Tuple of (atr, atr_pct)
        """
        recent = self.recent_data.iloc[-self.config.atr_period:]
        
        high_low = recent["high"].values - recent["low"].values
        high_close = np.abs(recent["high"].values - self.last_close)
        low_close = np.abs(recent["low"].values - self.last_close)
        
        tr_values = np.maximum(np.maximum(high_low, high_close), low_close)
        atr = tr_values.mean()
        atr_pct = atr / candle["close"] * 100
        
        return atr, atr_pct
    
    def _compute_bb_incremental(self, current_close: float) -> Dict:
        """
        Compute Bollinger Bands from recent data.
        
        Args:
            current_close: Current close price
        
        Returns:
            Dictionary with BB values
        """
        recent_closes = self.recent_data["close"].tail(self.config.bollinger_period).values
        
        middle = recent_closes.mean()
        std = recent_closes.std()
        
        upper = middle + self.config.bollinger_std * std
        lower = middle - self.config.bollinger_std * std
        width = (upper - lower) / middle * 100
        
        band_range = upper - lower
        position = ((current_close - lower) / band_range * 100) if band_range > 0 else 50.0
        position = max(0, min(100, position))
        
        return {
            "bb_middle": middle,
            "bb_upper": upper,
            "bb_lower": lower,
            "bb_width": width,
            "bb_position": position,
        }
