"""
Configuration files for AI training infrastructure.
"""

# Default feature configuration
DEFAULT_FEATURE_CONFIG = {
    "numeric_features": [
        "market_open", "market_high", "market_low", "market_close",
        "market_volume", "indicators_rsi_14"
    ],
    "categorical_features": [
        "market_regime"
    ],
    "rolling_windows": [5, 20, 60],
    "version": "1.0.0",
    "description": "Default trading features"
}

# Default training configuration
DEFAULT_TRAINING_CONFIG = {
    "train_window_days": 252,
    "test_window_days": 21,
    "step_size_days": 5,
    "min_sharpe": 0.5,
    "max_drawdown": -0.30,
    "min_win_rate": 0.45,
    "min_precision": 0.40,
    "min_accuracy": 0.50,
    "random_seed": 42,
    "verbose": True,
}

# Model types
MODEL_TYPES = {
    "regime_classifier": "regime",
    "trade_outcome_classifier": "trade_outcome",
    "return_regressor": "return",
    "risk_regressor": "risk",
}
