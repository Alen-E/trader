"""Core backtest engine with walk-forward loop."""

import logging
import uuid
from decimal import Decimal
from datetime import datetime
from typing import List, Dict, Tuple

from .portfolio import Portfolio
from .models import Trade, TradeType, EquityRecord
from .metrics import MetricsCalculator
from .exceptions import LookAheadBiasError, InsufficientDataError
from .config import BacktestConfig

logger = logging.getLogger(__name__)


class BacktestEngine:
    """Walk-forward backtesting engine with NO look-ahead bias."""
    
    def __init__(self, config: BacktestConfig):
        """Initialize backtest engine.
        
        Args:
            config: Backtest configuration.
        """
        self.config = config
        self.portfolio = Portfolio(config.initial_capital)
        self.current_time_index = 0
        
        logger.info(
            f"BacktestEngine initialized: symbol={config.symbol}, "
            f"capital={config.initial_capital}, "
            f"range=[{config.start_index}, {config.end_index}]"
        )
    
    def validate_data_access(self, requested_index: int, current_index: int) -> None:
        """Validate that no future data is accessed.
        
        Args:
            requested_index: Index of data being accessed.
            current_index: Current candle index in walk-forward loop.
            
        Raises:
            LookAheadBiasError: If future data is requested.
        """
        if requested_index >= current_index:
            raise LookAheadBiasError(
                f"Look-ahead bias detected: "
                f"requested index {requested_index} >= current {current_index}"
            )
    
    def process_candle(
        self,
        candle_index: int,
        candle: dict,
        strategy_signal: str,
        current_price: Decimal
    ) -> Tuple[bool, Dict]:
        """Process single candle.
        
        Args:
            candle_index: Index of candle in data.
            candle: OHLCV candle data.
            strategy_signal: BUY, SELL, or HOLD.
            current_price: Current close price.
            
        Returns:
            Tuple of (trade_executed, trade_details).
        """
        self.current_time_index = candle_index
        
        # Record equity before trade
        self.portfolio.record_equity(
            datetime.utcnow(),
            current_price
        )
        
        # Validate signal
        if strategy_signal not in ("BUY", "SELL", "HOLD"):
            logger.warning(f"Invalid signal: {strategy_signal}")
            return False, {}
        
        # Execute HOLD
        if strategy_signal == "HOLD":
            return False, {"signal": "HOLD"}
        
        # Execute BUY
        if strategy_signal == "BUY" and self.portfolio.position_quantity == 0:
            trade = self._create_buy_trade(current_price, candle_index)
            self.portfolio.open_position(trade, datetime.utcnow())
            return True, {"signal": "BUY", "trade_id": trade.trade_id}
        
        # Execute SELL
        if strategy_signal == "SELL" and self.portfolio.position_quantity > 0:
            pnl = self._execute_sell(current_price, candle_index)
            return True, {"signal": "SELL", "pnl": float(pnl)}
        
        return False, {"signal": strategy_signal, "reason": "No action"}
    
    def _create_buy_trade(self, price: Decimal, index: int) -> Trade:
        """Create buy trade.
        
        Args:
            price: Entry price.
            index: Candle index.
            
        Returns:
            Trade object.
        """
        # Calculate position size
        position_size = (
            self.portfolio.cash * self.config.position_size_pct
        )
        quantity = position_size / price
        
        # Add slippage
        slippage_amount = (
            price * self.config.max_slippage_bps / Decimal("10000")
        )
        execution_price = price + slippage_amount
        
        # Calculate fee
        notional = quantity * execution_price
        fee = notional * self.config.taker_fee_rate
        
        trade_id = str(uuid.uuid5(
            uuid.NAMESPACE_DNS,
            f"BUY|{price}|{quantity}|{index}"
        ))
        
        return Trade(
            trade_id=trade_id,
            timestamp=datetime.utcnow(),
            trade_type=TradeType.BUY,
            entry_price=execution_price,
            quantity=quantity,
            notional=notional,
            fee=fee,
            slippage=slippage_amount
        )
    
    def _execute_sell(self, exit_price: Decimal, index: int) -> Decimal:
        """Execute sell and close position.
        
        Args:
            exit_price: Exit price.
            index: Candle index.
            
        Returns:
            PnL from trade.
        """
        # Add slippage (worse for sell)
        slippage_amount = (
            exit_price * self.config.max_slippage_bps / Decimal("10000")
        )
        execution_price = exit_price - slippage_amount
        
        # Fee on proceeds
        proceeds = self.portfolio.position_quantity * execution_price
        fee = proceeds * self.config.taker_fee_rate
        
        trade_id = str(uuid.uuid5(
            uuid.NAMESPACE_DNS,
            f"SELL|{exit_price}|{self.portfolio.position_quantity}|{index}"
        ))
        
        trade = Trade(
            trade_id=trade_id,
            timestamp=datetime.utcnow(),
            trade_type=TradeType.SELL,
            entry_price=execution_price,
            quantity=self.portfolio.position_quantity,
            notional=proceeds,
            fee=fee,
            slippage=slippage_amount
        )
        
        return self.portfolio.close_position(trade, execution_price, datetime.utcnow())
    
    def get_results(self) -> Dict:
        """Get backtest results.
        
        Returns:
            Results dictionary with all metrics.
        """
        closed_trades = self.portfolio.get_closed_trades()
        equity_curve = self.portfolio.equity_history
        final_balance = self.portfolio.cash + self.portfolio.realized_pnl
        
        if not equity_curve:
            equity_curve = [EquityRecord(
                timestamp=datetime.utcnow(),
                equity=self.portfolio.initial_capital,
                cash=self.portfolio.cash,
                asset_value=Decimal("0"),
                open_positions=0
            )]
        
        metrics = MetricsCalculator.calculate_metrics(
            self.portfolio.initial_capital,
            final_balance,
            equity_curve,
            closed_trades
        )
        
        return {
            **metrics,
            "equity_curve": [float(rec.equity) for rec in equity_curve],
            "final_balance": float(final_balance)
        }
