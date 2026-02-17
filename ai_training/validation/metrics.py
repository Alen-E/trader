"""
Financial metrics and validation gates.

Calculates Sharpe, drawdown, win-rate, profit factor.
Implements hard gates for model approval.
"""

from typing import Tuple, Optional, Dict
import numpy as np
import pandas as pd
from dataclasses import dataclass


@dataclass
class FinancialMetrics:
    """Collection of financial performance metrics."""
    
    sharpe_ratio: float
    max_drawdown: float
    profit_factor: float
    win_rate: float
    precision: float
    recall: float
    auc_score: float
    accuracy: float
    false_positive_rate: float
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            'sharpe': self.sharpe_ratio,
            'max_drawdown': self.max_drawdown,
            'profit_factor': self.profit_factor,
            'win_rate': self.win_rate,
            'precision': self.precision,
            'recall': self.recall,
            'auc': self.auc_score,
            'accuracy': self.accuracy,
            'false_positive_rate': self.false_positive_rate,
        }


class MetricsCalculator:
    """Calculates financial metrics from predictions and actuals."""
    
    @staticmethod
    def calculate_returns(prices: np.ndarray) -> np.ndarray:
        """Calculate log returns from prices.
        
        Args:
            prices: Price series
        
        Returns:
            Log returns
        """
        prices = np.asarray(prices, dtype=np.float64)
        return np.diff(np.log(prices))
    
    @staticmethod
    def sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe ratio.
        
        Args:
            returns: Return series
            risk_free_rate: Annual risk-free rate
        
        Returns:
            Sharpe ratio (annualized for 252 trading days)
        """
        returns = np.asarray(returns, dtype=np.float64)
        returns = returns[~np.isnan(returns)]
        
        if len(returns) == 0:
            return np.nan
        
        excess_returns = returns - (risk_free_rate / 252)
        
        if np.std(excess_returns) == 0:
            return 0.0
        
        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)
    
    @staticmethod
    def max_drawdown(returns: np.ndarray) -> float:
        """Calculate maximum drawdown.
        
        Args:
            returns: Return series
        
        Returns:
            Maximum drawdown (as negative decimal, e.g., -0.30 for 30% DD)
        """
        returns = np.asarray(returns, dtype=np.float64)
        returns = returns[~np.isnan(returns)]
        
        if len(returns) == 0:
            return np.nan
        
        cumulative = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        
        return np.min(drawdown)
    
    @staticmethod
    def profit_factor(returns: np.ndarray) -> float:
        """Calculate profit factor (gross profit / gross loss).
        
        Args:
            returns: Return series
        
        Returns:
            Profit factor
        """
        returns = np.asarray(returns, dtype=np.float64)
        returns = returns[~np.isnan(returns)]
        
        gross_profit = np.sum(returns[returns > 0])
        gross_loss = np.abs(np.sum(returns[returns < 0]))
        
        if gross_loss == 0:
            return np.inf if gross_profit > 0 else 0.0
        
        return gross_profit / gross_loss
    
    @staticmethod
    def win_rate(returns: np.ndarray) -> float:
        """Calculate win rate (% of profitable trades).
        
        Args:
            returns: Return series
        
        Returns:
            Win rate (0-1)
        """
        returns = np.asarray(returns, dtype=np.float64)
        returns = returns[~np.isnan(returns)]
        
        if len(returns) == 0:
            return np.nan
        
        wins = np.sum(returns > 0)
        return wins / len(returns)
    
    @staticmethod
    def precision_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Calculate precision for binary classification.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
        
        Returns:
            Precision (TP / (TP + FP))
        """
        y_true = np.asarray(y_true, dtype=np.int32)
        y_pred = np.asarray(y_pred, dtype=np.int32)
        
        tp = np.sum((y_true == 1) & (y_pred == 1))
        fp = np.sum((y_true == 0) & (y_pred == 1))
        
        if tp + fp == 0:
            return 0.0
        
        return tp / (tp + fp)
    
    @staticmethod
    def recall_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Calculate recall for binary classification.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
        
        Returns:
            Recall (TP / (TP + FN))
        """
        y_true = np.asarray(y_true, dtype=np.int32)
        y_pred = np.asarray(y_pred, dtype=np.int32)
        
        tp = np.sum((y_true == 1) & (y_pred == 1))
        fn = np.sum((y_true == 1) & (y_pred == 0))
        
        if tp + fn == 0:
            return 0.0
        
        return tp / (tp + fn)
    
    @staticmethod
    def accuracy_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Calculate accuracy.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
        
        Returns:
            Accuracy (0-1)
        """
        y_true = np.asarray(y_true)
        y_pred = np.asarray(y_pred)
        
        return np.mean(y_true == y_pred)
    
    @staticmethod
    def false_positive_rate(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Calculate false positive rate.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
        
        Returns:
            FPR (FP / (FP + TN))
        """
        y_true = np.asarray(y_true, dtype=np.int32)
        y_pred = np.asarray(y_pred, dtype=np.int32)
        
        fp = np.sum((y_true == 0) & (y_pred == 1))
        tn = np.sum((y_true == 0) & (y_pred == 0))
        
        if fp + tn == 0:
            return 0.0
        
        return fp / (fp + tn)


class ValidationGates:
    """Implements hard gates for model approval.
    
    Models must pass ALL gates to be approved.
    """
    
    def __init__(
        self,
        min_sharpe: float = 0.5,
        max_drawdown: float = -0.30,  # 30% max
        min_win_rate: float = 0.45,
        min_precision: float = 0.40,
        min_accuracy: float = 0.50,
        max_false_positive_rate: float = 0.30,
    ):
        """Initialize validation gates.
        
        Args:
            min_sharpe: Minimum Sharpe ratio
            max_drawdown: Maximum allowed drawdown (negative)
            min_win_rate: Minimum win rate
            min_precision: Minimum precision
            min_accuracy: Minimum accuracy
            max_false_positive_rate: Maximum false positive rate
        """
        self.min_sharpe = min_sharpe
        self.max_drawdown = max_drawdown
        self.min_win_rate = min_win_rate
        self.min_precision = min_precision
        self.min_accuracy = min_accuracy
        self.max_false_positive_rate = max_false_positive_rate
    
    def validate(self, metrics: FinancialMetrics) -> Tuple[bool, Dict[str, bool]]:
        """Validate model against all gates.
        
        Args:
            metrics: Calculated metrics
        
        Returns:
            Tuple of (passes_all, gate_results_dict)
        """
        results = {
            'sharpe_gate': metrics.sharpe_ratio >= self.min_sharpe,
            'drawdown_gate': metrics.max_drawdown >= self.max_drawdown,
            'win_rate_gate': metrics.win_rate >= self.min_win_rate,
            'precision_gate': metrics.precision >= self.min_precision,
            'accuracy_gate': metrics.accuracy >= self.min_accuracy,
            'false_positive_gate': metrics.false_positive_rate <= self.max_false_positive_rate,
        }
        
        passes_all = all(results.values())
        
        return passes_all, results
    
    def summarize_failures(self, gate_results: Dict[str, bool]) -> str:
        """Generate explanatory message for failed gates.
        
        Args:
            gate_results: Gate results from validate()
        
        Returns:
            Human-readable failure message
        """
        failures = [gate for gate, passed in gate_results.items() if not passed]
        
        if not failures:
            return "All gates passed!"
        
        return f"Failed gates: {', '.join(failures)}"
