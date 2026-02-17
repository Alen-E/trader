"""
Feature Service - Production crypto feature engineering microservice.

Version: 2.0
Python: 3.11+

This package provides:
- 40+ technical indicators for OHLCV data
- Production data quality validation
- Zero look-ahead bias (backtesting safe)
- O(1) incremental updates (live trading ready)
- Comprehensive error handling & logging
"""

from app.config import FeatureConfig
from app.engineer import FeatureEngineer
from app.quality import DataQualityChecker
from app.incremental import IncrementalFeatureUpdater
from app.backtest import BacktestEngine
from app.metrics import FeatureMetrics, ExecutionTimer, ServiceMetrics

__version__ = "2.0"
__author__ = "Quantitative Trading Platform Team"

__all__ = [
    "FeatureConfig",
    "FeatureEngineer",
    "DataQualityChecker",
    "IncrementalFeatureUpdater",
    "BacktestEngine",
    "FeatureMetrics",
    "ExecutionTimer",
    "ServiceMetrics",
]
