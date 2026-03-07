"""
Simulator Adapter

The simulator implements the ExchangeAdapter interface exactly like live exchanges.
This allows it to be swapped in and out of the trading platform seamlessly.

Key principle: Simulator is fully deterministic and produces identical results every run.
"""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any, Tuple
from uuid import uuid4

from ..exchanges.adapter_interface import (
    ExchangeAdapter,
    ExchangeAuth,
    ExchangeCapabilities,
    ConnectionStatus,
    ExecutionMode,
)
from ..exchanges.canonical_models import (
    CanonicalOrder,
    CanonicalFill,
    CanonicalBalance,
    OrderSide,
    OrderType,
    OrderStatus,
    TimeInForce,
)

from .models import (
    SimulatorConfig,
    MarketCandle,
    SimulatedFill,
    SimulationResult,
)
from .market_replay import MarketReplayEngine
from .execution_simulator import ExecutionSimulator
from .determinism_verifier import DeterminismVerifier

logger = logging.getLogger(__name__)


class SimulatorAdapter(ExchangeAdapter):
    """
    Deterministic execution simulator implementing ExchangeAdapter interface.
    
    This adapter can be plugged into the trading platform exactly like Binance.
    Key differences:
    - History-driven (no real-time)
    - 100% deterministic
    - Fully reproducible
    - Perfect for backtesting and AI training
    
    Design: Same interface, different implementation.
    """
    
    def __init__(self, config: SimulatorConfig):
        """Initialize simulator adapter."""
        auth = ExchangeAuth(
            api_key="simulator",
            api_secret="simulator",
            testnet=True,
        )
        
        capabilities = ExchangeCapabilities(
            exchange_name="simulator",
            supports_spot=True,
            supports_futures=False,
            max_orders_per_second=10000,
            min_notional=Decimal("0.01"),
            taker_fee_rate=config.taker_fee,
            maker_fee_rate=config.maker_fee,
        )
        
        super().__init__("simulator", auth, capabilities)
        
        self.config = config
        self.replay_engine = MarketReplayEngine(config)
        self.execution_simulator = ExecutionSimulator(config)
        self.determinism_verifier = DeterminismVerifier()
        
        # State
        self.balances = config.initial_balances.copy()
        self.open_orders: Dict[str, CanonicalOrder] = {}
        self.fills: List[CanonicalFill] = []
        self.trade_history: List[Dict[str, Any]] = []
        
        self.run_id = str(uuid4())
        self.simulation_result: Optional[SimulationResult] = None
        
        logger.info(f"SimulatorAdapter initialized: run_id={self.run_id}")
    
    async def connect(self) -> bool:
        """Connect to simulator."""
        self.status = ConnectionStatus.CONNECTED
        self.last_health_check = datetime.utcnow()
        logger.info("Simulator connected")
        return True
    
    async def disconnect(self) -> bool:
        """Disconnect from simulator."""
        self.status = ConnectionStatus.DISCONNECTED
        
        # Record final state
        self.simulation_result = SimulationResult(
            run_id=self.run_id,
            config=self.config,
            total_trades=len(self.fills),
            final_balances=self.balances.copy(),
        )
        
        logger.info(
            f"Simulator disconnected. Trades: {len(self.fills)}, "
            f"Final balance: {self.balances}"
        )
        return True
    
    async def place_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        order_type: str = "LIMIT",
        user_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Place order in simulator.
        
        Returns canonical response matching live exchange API.
        """
        try:
            # Validate inputs
            if not self._validate_order(symbol, side, quantity, price, order_type):
                return False, {"error": "Invalid order parameters"}
            
            # Generate order IDs
            order_id = str(uuid4())
            exchange_order_id = f"sim_{self.run_id[:8]}_{len(self.open_orders)}"
            
            # Create canonical order
            canonical_order = CanonicalOrder(
                order_id=order_id,
                exchange_order_id=exchange_order_id,
                exchange_name="simulator",
                symbol=symbol,
                side=OrderSide(side),
                order_type=OrderType(order_type),
                price=price,
                quantity=quantity,
                user_id=user_id or "simulator",
                strategy_id=strategy_id,
                status=OrderStatus.OPEN,
                time_in_force=TimeInForce.GTC,
                created_at=datetime.utcnow(),
            )
            
            # Store order
            self.open_orders[order_id] = canonical_order
            
            logger.info(
                f"Order placed: {order_id} {side} {quantity} {symbol} @ {price}"
            )
            
            # Return response matching Binance format
            return True, {
                "order_id": order_id,
                "exchange_order_id": exchange_order_id,
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "price": str(price) if price else "MARKET",
                "order_type": order_type,
                "status": "OPEN",
                "created_at": canonical_order.created_at.isoformat(),
            }
        
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return False, {"error": str(e)}
    
    async def cancel_order(
        self,
        symbol: str,
        order_id: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        """Cancel order in simulator."""
        try:
            if order_id not in self.open_orders:
                return False, {"error": f"Order not found: {order_id}"}
            
            order = self.open_orders[order_id]
            del self.open_orders[order_id]
            
            logger.info(f"Order cancelled: {order_id}")
            
            return True, {
                "order_id": order_id,
                "status": "CANCELLED",
            }
        
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return False, {"error": str(e)}
    
    async def get_open_orders(self, symbol: str) -> Tuple[bool, List[Dict[str, Any]]]:
        """Get open orders."""
        try:
            orders = []
            for order in self.open_orders.values():
                if order.symbol == symbol:
                    orders.append({
                        "order_id": order.order_id,
                        "exchange_order_id": order.exchange_order_id,
                        "symbol": order.symbol,
                        "side": order.side.value,
                        "quantity": str(order.quantity),
                        "filled_quantity": str(order.filled_quantity),
                        "price": str(order.price) if order.price else None,
                        "status": order.status.value,
                    })
            
            return True, orders
        
        except Exception as e:
            logger.error(f"Error getting open orders: {e}")
            return False, []
    
    async def get_positions(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """Get positions (not applicable for spot trading)."""
        return True, []
    
    async def get_balances(self) -> Tuple[bool, Dict[str, Decimal]]:
        """Get current balances."""
        try:
            return True, self.balances.copy()
        except Exception as e:
            logger.error(f"Error getting balances: {e}")
            return False, {}
    
    async def get_fills(
        self,
        symbol: str,
        limit: int = 100
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Get recent fills."""
        try:
            fills = []
            for fill in self.fills[-limit:]:
                if fill.symbol == symbol or symbol == "":
                    fills.append({
                        "fill_id": fill.fill_id,
                        "order_id": fill.order_id,
                        "symbol": fill.symbol,
                        "side": fill.side.value,
                        "filled_quantity": str(fill.filled_quantity),
                        "fill_price": str(fill.fill_price),
                        "fee": str(fill.fee_amount),
                        "fee_asset": fill.fee_asset,
                        "timestamp": fill.timestamp.isoformat(),
                    })
            
            return True, fills
        
        except Exception as e:
            logger.error(f"Error getting fills: {e}")
            return False, []
    
    async def health_check(self) -> Tuple[ConnectionStatus, Optional[str]]:
        """Health check."""
        self.last_health_check = datetime.utcnow()
        return self.status, None
    
    def execute_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        candle: MarketCandle,
    ) -> SimulatedFill:
        """
        Execute market order (called during backtest).
        """
        order_id = f"market_{len(self.trade_history)}"
        success, fill = self.execution_simulator.submit_market_order(
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            candle=candle,
        )
        
        if success:
            self._apply_fill(fill)
        
        return fill
    
    def execute_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        limit_price: Decimal,
        candle: MarketCandle,
    ) -> SimulatedFill:
        """
        Execute limit order (called during backtest).
        """
        order_id = f"limit_{len(self.trade_history)}"
        success, fill = self.execution_simulator.submit_limit_order(
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            limit_price=limit_price,
            candle=candle,
        )
        
        if success and fill.quantity > 0:
            self._apply_fill(fill)
        
        return fill
    
    def _apply_fill(self, simulated_fill: SimulatedFill) -> None:
        """Apply a fill to balances and record it."""
        # Convert to canonical fill
        canonical_fill = CanonicalFill(
            fill_id=simulated_fill.fill_id,
            order_id=simulated_fill.order_id,
            symbol=simulated_fill.symbol,
            side=OrderSide(simulated_fill.side),
            filled_quantity=simulated_fill.quantity,
            fill_price=simulated_fill.price,
            fee_amount=simulated_fill.fee,
            fee_asset=simulated_fill.fee_asset,
            timestamp=simulated_fill.timestamp,
        )
        
        self.fills.append(canonical_fill)
        
        # Update balances
        currency, quote = simulated_fill.symbol.split("/")
        
        if simulated_fill.side == "BUY":
            self.balances[currency] = self.balances.get(currency, Decimal("0")) + simulated_fill.quantity
            self.balances[quote] = self.balances.get(quote, Decimal("0")) - (
                simulated_fill.notional + simulated_fill.fee
            )
        else:
            self.balances[currency] = self.balances.get(currency, Decimal("0")) - simulated_fill.quantity
            self.balances[quote] = self.balances.get(quote, Decimal("0")) + (
                simulated_fill.notional - simulated_fill.fee
            )
        
        # Record trade
        self.trade_history.append({
            "fill_id": canonical_fill.fill_id,
            "timestamp": canonical_fill.timestamp.isoformat(),
            "symbol": canonical_fill.symbol,
            "side": canonical_fill.side.value,
            "quantity": str(canonical_fill.filled_quantity),
            "price": str(canonical_fill.fill_price),
            "fee": str(canonical_fill.fee_amount),
        })
    
    def set_market_data(self, candles: List[MarketCandle]) -> None:
        """Load market data for backtest."""
        self.replay_engine.add_candles(candles)
        logger.info(f"Loaded {len(candles)} candles for backtest")
    
    def get_market_replay_engine(self) -> MarketReplayEngine:
        """Get the replay engine for manual control."""
        return self.replay_engine
    
    def get_determinism_verifier(self) -> DeterminismVerifier:
        """Get determinism verifier."""
        return self.determinism_verifier
    
    def get_simulation_result(self) -> Optional[SimulationResult]:
        """Get final simulation result."""
        return self.simulation_result
    
    def _validate_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Optional[Decimal],
        order_type: str,
    ) -> bool:
        """Validate order parameters."""
        if side not in ("BUY", "SELL"):
            return False
        
        if quantity <= 0:
            return False
        
        if order_type == "LIMIT" and (price is None or price <= 0):
            return False
        
        if order_type not in ("MARKET", "LIMIT"):
            return False
        
        return True
