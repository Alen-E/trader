"""Custom exceptions for backtest service."""


class BacktestException(Exception):
    """Base backtest exception."""
    pass


class LookAheadBiasError(BacktestException):
    """Raised when future data is accessed during backtest."""
    pass


class InsufficientDataError(BacktestException):
    """Raised when there's not enough data for backtest."""
    pass


class PortfolioException(BacktestException):
    """Raised for portfolio errors."""
    pass


class MetricsException(BacktestException):
    """Raised for metrics calculation errors."""
    pass
