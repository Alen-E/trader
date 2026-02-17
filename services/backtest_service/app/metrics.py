"""Performance metrics calculation."""

import logging
from decimal import Decimal
from typing import List
import numpy as np

from .models import EquityRecord, Trade
from .exceptions import MetricsException

logger = logging.getLogger(__name__)


class MetricsCalculator:
    """Calculate professional performance metrics."""
    
    @staticmethod
    def calculate_sharpe_ratio(
        equity_curve: List[EquityRecord],
        risk_free_rate: float = 0.0,
        periods_per_year: int = 365
    ) -> float:
        """Calculate annualized Sharpe ratio.
        
        Args:
            equity_curve: List of equity records.
            risk_free_rate: Annual risk-free rate.
            periods_per_year: Trading periods per year (crypto: 365).
            
        Returns:
            Annualized Sharpe ratio.
        """
        if len(equity_curve) < 2:
            return 0.0
        
        # Calculate daily returns
        equities = [float(rec.equity) for rec in equity_curve]
        returns = np.diff(equities) / np.array(equities[:-1])
        
        if len(returns) == 0 or np.std(returns) == 0:
            return 0.0
        
        # Annualized Sharpe
        excess_return = np.mean(returns) - (risk_free_rate / periods_per_year)
        std_dev = np.std(returns)
        
        sharpe = (excess_return / std_dev) * np.sqrt(periods_per_year)
        return float(sharpe)
    
    @staticmethod
    def calculate_max_drawdown(equity_curve: List[EquityRecord]) -> float:
        """Calculate maximum drawdown.
        
        Args:
            equity_curve: List of equity records.
            
        Returns:
            Maximum drawdown as percentage (0.05 = 5%).
        """
        if not equity_curve:
            return 0.0
        
        equities = np.array([float(rec.equity) for rec in equity_curve])
        
        if len(equities) == 0:
            return 0.0
        
        running_max = np.maximum.accumulate(equities)
        drawdowns = (equities - running_max) / running_max
        
        max_dd = float(np.min(drawdowns))
        return abs(max_dd)
    
    @staticmethod
    def calculate_total_return(initial: Decimal, final: Decimal) -> float:
        """Calculate total return percentage.
        
        Args:
            initial: Initial capital.
            final: Final capital.
            
        Returns:
            Total return as percentage (0.05 = 5%).
        """
        if initial <= 0:
            return 0.0
        
        return float((final - initial) / initial)
    
    @staticmethod
    def calculate_win_rate(winning_trades: int, total_trades: int) -> float:
        """Calculate win rate.
        
        Args:
            winning_trades: Number of winning trades.
            total_trades: Total trades executed.
            
        Returns:
            Win rate (0-1).
        """
        if total_trades == 0:
            return 0.0
        
        return winning_trades / total_trades
    
    @staticmethod
    def calculate_profit_factor(
        total_wins: Decimal,
        total_losses: Decimal
    ) -> float:
        """Calculate profit factor.
        
        Args:
            total_wins: Sum of all winning trades.
            total_losses: Absolute sum of all losing trades.
            
        Returns:
            Profit factor (wins / losses).
        """
        if total_losses <= 0:
            return float(total_wins) if total_wins > 0 else 0.0
        
        return float(total_wins / total_losses)
    
    @staticmethod
    def calculate_metrics(
        initial_capital: Decimal,
        final_balance: Decimal,
        equity_curve: List[EquityRecord],
        closed_trades: List[Trade]
    ) -> dict:
        """Calculate all metrics at once.
        
        Args:
            initial_capital: Starting capital.
            final_balance: Final equity.
            equity_curve: Equity history.
            closed_trades: Completed trades with PnL.
            
        Returns:
            Dictionary with all metrics.
        """
        wins = [t for t in closed_trades if t.pnl and t.pnl > 0]
        losses = [t for t in closed_trades if t.pnl and t.pnl < 0]
        
        total_wins = sum(t.pnl for t in wins) if wins else Decimal("0")
        total_losses = abs(sum(t.pnl for t in losses)) if losses else Decimal("0")
        
        return {
            "total_return_pct": (
                MetricsCalculator.calculate_total_return(initial_capital, final_balance) * 100
            ),
            "win_rate": MetricsCalculator.calculate_win_rate(len(wins), len(closed_trades)),
            "average_win": float(total_wins / len(wins)) if wins else 0.0,
            "average_loss": float(total_losses / len(losses)) if losses else 0.0,
            "profit_factor": MetricsCalculator.calculate_profit_factor(total_wins, total_losses),
            "max_drawdown_pct": MetricsCalculator.calculate_max_drawdown(equity_curve) * 100,
            "sharpe_ratio": MetricsCalculator.calculate_sharpe_ratio(equity_curve),
            "total_trades": len(closed_trades),
            "winning_trades": len(wins),
            "losing_trades": len(losses)
        }
