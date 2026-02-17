"""Portfolio management and tracking."""

import logging
from decimal import Decimal
from datetime import datetime
from typing import List, Optional

from .models import Trade, PortfolioState, EquityRecord, TradeType
from .exceptions import PortfolioException

logger = logging.getLogger(__name__)


class Portfolio:
    """Portfolio manager with PnL, drawdown, and equity tracking."""
    
    def __init__(self, initial_capital: Decimal):
        """Initialize portfolio.
        
        Args:
            initial_capital: Starting capital in USD.
        """
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.position_quantity = Decimal("0")
        self.position_entry_price: Optional[Decimal] = None
        self.buy_fee = Decimal("0")  # Store buy fee for PnL calculation
        
        self.trades: List[Trade] = []
        self.equity_history: List[EquityRecord] = []
        self.peak_equity = initial_capital
        self.realized_pnl = Decimal("0")
        
        logger.info(f"Portfolio initialized: capital={initial_capital}")
    
    def get_equity(self, current_price: Decimal) -> Decimal:
        """Get current total equity.
        
        Args:
            current_price: Current asset price.
            
        Returns:
            Total equity (cash + position value).
        """
        position_value = self.position_quantity * current_price
        return self.cash + position_value
    
    def get_drawdown(self, current_equity: Decimal) -> Decimal:
        """Calculate current drawdown.
        
        Args:
            current_equity: Current equity value.
            
        Returns:
            Drawdown as decimal (0.05 = 5%).
        """
        if self.peak_equity <= 0:
            return Decimal("0")
        
        drawdown = (self.peak_equity - current_equity) / self.peak_equity
        return max(drawdown, Decimal("0"))
    
    def open_position(self, trade: Trade, timestamp: datetime) -> None:
        """Open a long position.
        
        Args:
            trade: Trade with entry details.
            timestamp: Execution timestamp.
            
        Raises:
            PortfolioException: If position already open or insufficient cash.
        """
        if self.position_quantity > 0:
            raise PortfolioException("Position already open")
        
        cost = trade.notional + trade.fee
        if cost > self.cash:
            raise PortfolioException(
                f"Insufficient cash: need {cost}, have {self.cash}"
            )
        
        self.cash -= cost
        self.position_quantity = trade.quantity
        self.position_entry_price = trade.entry_price
        self.buy_fee = trade.fee  # Store buy fee for proper PnL calculation
        self.trades.append(trade)
        
        logger.info(
            f"Position opened: {trade.quantity} @ {trade.entry_price}, "
            f"cost={cost}, cash={self.cash}"
        )
    
    def close_position(self, trade: Trade, exit_price: Decimal, timestamp: datetime) -> Decimal:
        """Close open position.
        
        Args:
            trade: Trade with entry details.
            exit_price: Exit price.
            timestamp: Exit timestamp.
            
        Returns:
            PnL from closed position.
            
        Raises:
            PortfolioException: If no position open.
        """
        if self.position_quantity <= 0:
            raise PortfolioException("No position to close")
        
        # Calculate PnL
        # Proceeds = exit price * quantity - closing fee
        proceeds = self.position_quantity * exit_price - trade.fee
        # Entry cost (already deducted from cash when opening)
        entry_cost = self.position_quantity * self.position_entry_price
        # PnL = proceeds from closing - entry cost - allocated buy fee
        pnl = proceeds - entry_cost - self.buy_fee
        
        self.cash += proceeds
        self.realized_pnl += pnl
        
        # Record trade
        close_trade = Trade(
            trade_id=trade.trade_id,
            timestamp=timestamp,
            trade_type=TradeType.SELL,
            entry_price=self.position_entry_price,
            quantity=self.position_quantity,
            notional=self.position_quantity * exit_price,
            fee=trade.fee,
            slippage=trade.slippage,
            exit_price=exit_price,
            exit_time=timestamp,
            pnl=pnl
        )
        self.trades.append(close_trade)
        
        # Clear position
        self.position_quantity = Decimal("0")
        self.position_entry_price = None
        self.buy_fee = Decimal("0")  # Reset buy fee
        
        logger.info(
            f"Position closed: PnL={pnl}, "
            f"exit_price={exit_price}, cash={self.cash}"
        )
        
        return pnl
    
    def record_equity(self, timestamp: datetime, current_price: Decimal) -> EquityRecord:
        """Record equity snapshot.
        
        Args:
            timestamp: Snapshot timestamp.
            current_price: Current asset price.
            
        Returns:
            Equity record.
        """
        equity = self.get_equity(current_price)
        
        # Update peak
        if equity > self.peak_equity:
            self.peak_equity = equity
        
        record = EquityRecord(
            timestamp=timestamp,
            equity=equity,
            cash=self.cash,
            asset_value=self.position_quantity * current_price if self.position_quantity > 0 else Decimal("0"),
            open_positions=1 if self.position_quantity > 0 else 0
        )
        
        self.equity_history.append(record)
        return record
    
    def get_trades(self) -> List[Trade]:
        """Get all trades."""
        return self.trades
    
    def get_open_trades(self) -> List[Trade]:
        """Get buy trades (opens)."""
        return [t for t in self.trades if t.trade_type == TradeType.BUY]
    
    def get_closed_trades(self) -> List[Trade]:
        """Get completed trades with PnL."""
        return [t for t in self.trades if t.pnl is not None]
    
    def get_winning_trades(self) -> List[Trade]:
        """Get winning trades."""
        return [t for t in self.get_closed_trades() if t.pnl > 0]
    
    def get_losing_trades(self) -> List[Trade]:
        """Get losing trades."""
        return [t for t in self.get_closed_trades() if t.pnl < 0]
    
    def get_total_return(self) -> Decimal:
        """Get total return as decimal."""
        if self.initial_capital <= 0:
            return Decimal("0")
        
        current = self.cash + self.realized_pnl
        return (current - self.initial_capital) / self.initial_capital
    
    def get_statistics(self) -> dict:
        """Get portfolio statistics."""
        closed = self.get_closed_trades()
        wins = self.get_winning_trades()
        losses = self.get_losing_trades()
        
        total_wins = sum(t.pnl for t in wins) if wins else Decimal("0")
        total_losses = abs(sum(t.pnl for t in losses)) if losses else Decimal("0")
        
        profit_factor = (
            float(total_wins / total_losses) if total_losses > 0 else (
                float(total_wins) if total_wins > 0 else 0.0
            )
        )
        
        avg_win = float(total_wins / len(wins)) if wins else 0.0
        avg_loss = float(total_losses / len(losses)) if losses else 0.0
        
        return {
            "total_trades": len(closed),
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": len(wins) / len(closed) if closed else 0.0,
            "average_win": avg_win,
            "average_loss": avg_loss,
            "profit_factor": profit_factor,
            "realized_pnl": float(self.realized_pnl),
            "total_return": float(self.get_total_return())
        }
