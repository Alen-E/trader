"""Portfolio manager for tracking positions, PnL, and performance metrics.

Provides:
- Current position tracking
- Historical position analysis
- Performance attribution
- Leverage and margin calculation
"""

import logging
from decimal import Decimal
from typing import List, Optional, Dict
from datetime import datetime

from .models import Position, Side

logger = logging.getLogger(__name__)


class PortfolioManager:
    """Manages portfolio state, positions, and performance tracking.
    
    Tracks:
    - Current open position
    - Historical positions
    - Realized and unrealized PnL
    - Performance metrics (Sharpe, max drawdown, etc)
    """
    
    def __init__(self, initial_balance: Decimal):
        """Initialize portfolio manager.
        
        Args:
            initial_balance: Starting portfolio balance (Decimal).
        """
        self.initial_balance = initial_balance
        self.current_balance = initial_balance
        self.peak_balance = initial_balance
        
        self.open_positions: Dict[str, Position] = {}
        self.closed_positions: List[Position] = []
        self.trade_history: List[Dict] = []
        
        logger.debug(f"PortfolioManager initialized: {initial_balance}")
    
    def add_position(self, position: Position) -> None:
        """Add an open position.
        
        Args:
            position: Position object to open.
        """
        self.open_positions[position.position_id] = position
        logger.debug(f"Position opened: {position.position_id}")
    
    def close_position(self, position_id: str, close_price: Decimal, sell_fee: Decimal) -> Decimal:
        """Close an open position and realize PnL.
        
        Args:
            position_id: ID of position to close.
            close_price: Price at which to close (Decimal).
            sell_fee: Fee for closing the position (Decimal).
            
        Returns:
            Realized PnL (Decimal, can be negative).
            
        Raises:
            ValueError: If position not found.
        """
        if position_id not in self.open_positions:
            raise ValueError(f"Position not found: {position_id}")
        
        position = self.open_positions.pop(position_id)
        
        # Calculate realized PnL: (close_price - entry_price) * quantity - sell_fee - entry_fee
        if position.side == Side.BUY:
            pnl = (close_price - position.entry_price) * position.quantity - sell_fee - position.entry_fee
        else:  # SELL
            pnl = (position.entry_price - close_price) * position.quantity - sell_fee - position.entry_fee
        
        position.unrealized_pnl = pnl
        position.last_updated = datetime.utcnow()
        
        self.closed_positions.append(position)
        
        # Record in trade history
        self.trade_history.append({
            "position_id": position_id,
            "side": position.side.value,
            "entry_price": float(position.entry_price),
            "close_price": float(close_price),
            "quantity": float(position.quantity),
            "entry_fee": float(position.entry_fee),
            "sell_fee": float(sell_fee),
            "realized_pnl": float(pnl),
            "duration": (
                position.last_updated - position.created_at
            ).total_seconds() if position.last_updated and position.created_at else None
        })\n        \n        logger.info(\n            f\"Position closed: {position_id}, PnL={pnl:.8f}, \"\n            f\"Duration={self.trade_history[-1]['duration']}s\"\n        )\n        \n        return pnl\n    \n    def update_position_pnl(self, position_id: str, current_price: Decimal) -> None:\n        \"\"\"Update unrealized PnL for a position.\n        \n        Args:\n            position_id: Position ID to update.\n            current_price: Current market price (Decimal).\n        \"\"\"\n        if position_id in self.open_positions:\n            self.open_positions[position_id].update_pnl(current_price)\n    \n    def update_balance(self, new_balance: Decimal) -> None:\n        \"\"\"Update current portfolio balance.\n        \n        Args:\n            new_balance: Updated balance (Decimal).\n        \"\"\"\n        self.current_balance = new_balance\n        self.peak_balance = max(self.peak_balance, new_balance)\n    \n    def get_total_unrealized_pnl(self) -> Decimal:\n        \"\"\"Calculate total unrealized PnL from open positions.\n        \n        Returns:\n            Sum of unrealized PnL (Decimal).\n        \"\"\"\n        return sum(\n            (p.unrealized_pnl for p in self.open_positions.values()),\n            Decimal(\"0\")\n        )\n    \n    def get_total_realized_pnl(self) -> Decimal:\n        \"\"\"Calculate total realized PnL from closed positions.\n        \n        Returns:\n            Sum of realized PnL (Decimal).\n        \"\"\"\n        return sum(\n            (p.unrealized_pnl for p in self.closed_positions),\n            Decimal(\"0\")\n        )\n    \n    def get_total_pnl(self) -> Decimal:\n        \"\"\"Get total PnL (realized + unrealized).\n        \n        Returns:\n            Total PnL (Decimal).\n        \"\"\"\n        return self.get_total_realized_pnl() + self.get_total_unrealized_pnl()\n    \n    def get_performance_metrics(self) -> Dict:\n        \"\"\"Calculate performance metrics.\n        \n        Returns:\n            Dict with performance metrics.\n        \"\"\"\n        total_return = (self.current_balance - self.initial_balance) / self.initial_balance\n        max_drawdown = (\n            (self.peak_balance - self.current_balance) / self.peak_balance\n            if self.peak_balance > 0 else Decimal(\"0\")\n        )\n        \n        # Winning and losing trades\n        winning_trades = [t for t in self.trade_history if t[\"realized_pnl\"] > 0]\n        losing_trades = [t for t in self.trade_history if t[\"realized_pnl\"] < 0]\n        \n        win_rate = len(winning_trades) / len(self.trade_history) if self.trade_history else 0\n        avg_win = (\n            sum(t[\"realized_pnl\"] for t in winning_trades) / len(winning_trades)\n            if winning_trades else 0\n        )\n        avg_loss = (\n            sum(t[\"realized_pnl\"] for t in losing_trades) / len(losing_trades)\n            if losing_trades else 0\n        )\n        \n        return {\n            \"total_return\": float(total_return),\n            \"max_drawdown\": float(max_drawdown),\n            \"trades_count\": len(self.trade_history),\n            \"winning_trades\": len(winning_trades),\n            \"losing_trades\": len(losing_trades),\n            \"win_rate\": win_rate,\n            \"avg_win\": float(avg_win),\n            \"avg_loss\": float(avg_loss),\n            \"profit_factor\": float(abs(avg_win / avg_loss)) if avg_loss != 0 else 0,\n            \"current_balance\": float(self.current_balance),\n            \"peak_balance\": float(self.peak_balance),\n            \"unrealized_pnl\": float(self.get_total_unrealized_pnl()),\n            \"realized_pnl\": float(self.get_total_realized_pnl())\n        }\n    \n    def get_open_positions(self) -> List[Position]:\n        \"\"\"Get all open positions.\n        \n        Returns:\n            List of open Position objects.\n        \"\"\"\n        return list(self.open_positions.values())\n    \n    def get_position(self, position_id: str) -> Optional[Position]:\n        \"\"\"Get a specific position.\n        \n        Args:\n            position_id: ID of position to retrieve.\n            \n        Returns:\n            Position object or None if not found.\n        \"\"\"\n        return self.open_positions.get(position_id)\n    \n    def has_open_positions(self) -> bool:\n        \"\"\"Check if any positions are open.\n        \n        Returns:\n            True if open positions exist, False otherwise.\n        \"\"\"\n        return len(self.open_positions) > 0\n    \n    def export_trade_history(self) -> str:\n        \"\"\"Export trade history as CSV.\n        \n        Returns:\n            CSV formatted trade history.\n        \"\"\"\n        if not self.trade_history:\n            return \"No trades executed\"\n        \n        lines = [\n            \"position_id,side,entry_price,close_price,quantity,realized_pnl,duration_seconds\"\n        ]\n        for trade in self.trade_history:\n            lines.append(\n                f\"{trade['position_id']},{trade['side']},\"\n                f\"{trade['entry_price']},{trade['close_price']},\"\n                f\"{trade['quantity']},{trade['realized_pnl']},\"\n                f\"{trade['duration']}\"\n            )\n        \n        return \"\\n\".join(lines)


# Backward compatibility alias
Portfolio = PortfolioManager
