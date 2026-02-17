"""Test configuration and shared fixtures for Strategy Service tests."""
import sys
from pathlib import Path

# Add parent directory to path to allow imports
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

# Import fixtures from fixtures.conftest to make them available to all tests
from fixtures.conftest import (
    strategy_config,
    filter_config,
    service_config,
    bullish_features,
    bearish_features,
    ranging_features,
    feature_data_bullish,
    feature_data_bearish,
    feature_data_ranging,
)

__all__ = [
    "strategy_config",
    "filter_config",
    "service_config",
    "bullish_features",
    "bearish_features",
    "ranging_features",
    "feature_data_bullish",
    "feature_data_bearish",
    "feature_data_ranging",
]

