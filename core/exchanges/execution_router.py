"""
Execution Router

Routes orders to appropriate execution backend (simulator, live, dry-run).
Enforces kill switches and risk gates.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Dict, Optional, Tuple, List
from enum import Enum

from .adapter_interface import ExchangeAdapter, ExecutionMode, ConnectionStatus
from .canonical_models import CanonicalOrder, CanonicalFill

logger = logging.getLogger(__name__)


class ExecutionTarget(str, Enum):
    """Execution target."""
    SIMULATOR = "simulator"
    BINANCE_SPOT = "binance_spot"
    BINANCE_FUTURES = "binance_futures"
    BYBIT_SPOT = "bybit_spot"
    BYBIT_FUTURES = "bybit_futures"
    DRY_RUN = "dry_run"
    MOCK = "mock"


@dataclass
class ExecutionConfig:
    """Execution configuration."""
    
    mode: ExecutionMode = ExecutionMode.SIMULATOR
    target: ExecutionTarget = ExecutionTarget.SIMULATOR
    
    # Kill switches
    global_kill_switch: bool = False
    per_user_kill_switches: Dict[str, bool] = None
    
    # Risk limits
    max_order_size: Decimal = Decimal("100000")  # USD
    max_position_exposure: Decimal = Decimal("1000000")  # USD
    max_daily_loss: Decimal = Decimal("10000")  # USD
    max_orders_per_minute: int = 100
    
    # Slippage tolerance
    max_slippage_bps: int = 50  # basis points
    
    def __post_init__(self):
        if self.per_user_kill_switches is None:
            self.per_user_kill_switches = {}


class ExecutionRouter:
    """Routes orders to appropriate execution backend."""
    
    def __init__(self, config: ExecutionConfig):
        self.config = config
        self.adapters: Dict[ExecutionTarget, ExchangeAdapter] = {}
        self.execution_history: List[Dict] = []
        self.daily_loss: Decimal = Decimal("0")
        self.orders_this_minute: Dict[str, int] = {}  # user_id -> count
        
    def register_adapter(
        self,
        target: ExecutionTarget,
        adapter: ExchangeAdapter,
    ) -> None:
        """Register an exchange adapter."""
        self.adapters[target] = adapter
        logger.info(f"Adapter registered: {target}")
    
    async def route_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        order_type: str = "LIMIT",
        user_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Tuple[bool, Dict]:
        """
        Route an order to appropriate backend.
        
        Returns:
            Tuple of (success: bool, response: Dict)
        """
        try:
            # Kill switch checks
            if self.config.global_kill_switch:
                return False, {"error": "Global kill switch is active"}
            
            if user_id and self.config.per_user_kill_switches.get(user_id):
                return False, {"error": f"Kill switch active for user {user_id}"}
            
            # Risk validation
            notional = quantity * (price or Decimal("50000"))
            
            if notional > self.config.max_order_size:
                return False, {
                    "error": f"Order size {notional} exceeds max {self.config.max_order_size}"
                }
            
            if self.daily_loss > self.config.max_daily_loss:
                return False, {
                    "error": f"Daily loss limit exceeded: {self.daily_loss}"
                }
            
            # Rate limit
            if user_id:
                count = self.orders_this_minute.get(user_id, 0)
                if count >= self.config.max_orders_per_minute:
                    return False, {
                        "error": f"Rate limit: {count} orders/minute"
                    }
                self.orders_this_minute[user_id] = count + 1
            
            # Get appropriate adapter
            target = self.config.target
            if target not in self.adapters:
                return False, {
                    "error": f"No adapter for target: {target}"
                }
            
            adapter = self.adapters[target]
            
            # Check connection
            if target != ExecutionTarget.SIMULATOR and not adapter.is_connected():
                status, error = await adapter.health_check()
                if status != ConnectionStatus.CONNECTED:
                    return False, {
                        "error": f"Adapter not connected: {error}"
                    }
            
            # Route to adapter
            success, response = await adapter.place_order(
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                order_type=order_type,
                user_id=user_id,
                strategy_id=strategy_id,
                idempotency_key=idempotency_key,
            )
            
            # Log execution
            self.execution_history.append({
                "timestamp": datetime.utcnow().isoformat(),
                "target": target.value,
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "success": success,
            })
            
            if success:
                logger.info(f"Order routed to {target}: {response}")
            else:
                logger.warning(f"Order routing failed: {response}")
            
            return success, response
        
        except Exception as e:
            logger.error(f"Route order failed: {e}")
            return False, {"error": str(e)}
    
    async def route_cancel(
        self,
        symbol: str,
        order_id: str,
    ) -> Tuple[bool, Dict]:
        """Route a cancel request."""
        try:
            target = self.config.target
            if target not in self.adapters:
                return False, {"error": f"No adapter for target: {target}"}
            
            adapter = self.adapters[target]
            success, response = await adapter.cancel_order(symbol, order_id)
            
            logger.info(f"Cancel routed to {target}: order_id={order_id}")
            return success, response
        
        except Exception as e:
            logger.error(f"Route cancel failed: {e}")
            return False, {"error": str(e)}
    
    async def get_open_orders(
        self,
        symbol: Optional[str] = None,
    ) -> Tuple[bool, List[Dict]]:
        """Get open orders from active adapter."""
        try:
            target = self.config.target
            if target not in self.adapters:
                return False, []
            
            adapter = self.adapters[target]
            return await adapter.get_open_orders(symbol)
        
        except Exception as e:
            logger.error(f"Get open orders failed: {e}")
            return False, []
    
    async def get_balances(self) -> Tuple[bool, Dict[str, Decimal]]:
        """Get balances from active adapter."""
        try:
            target = self.config.target
            if target not in self.adapters:
                return False, {}
            
            adapter = self.adapters[target]
            return await adapter.get_balances()
        
        except Exception as e:
            logger.error(f"Get balances failed: {e}")
            return False, {}
    
    def activate_kill_switch(self, user_id: Optional[str] = None) -> None:
        """Activate kill switch (global or per-user)."""
        if user_id:
            self.config.per_user_kill_switches[user_id] = True
            logger.warning(f"Kill switch activated for user: {user_id}")
        else:
            self.config.global_kill_switch = True
            logger.critical("GLOBAL KILL SWITCH ACTIVATED")
    
    def deactivate_kill_switch(self, user_id: Optional[str] = None) -> None:
        """Deactivate kill switch."""
        if user_id:
            self.config.per_user_kill_switches[user_id] = False
            logger.info(f"Kill switch deactivated for user: {user_id}")
        else:
            self.config.global_kill_switch = False
            logger.info("Global kill switch deactivated")
    
    def get_status(self) -> Dict:
        """Get router status."""
        adapter = self.adapters.get(self.config.target)
        adapter_status = (
            adapter.status.value if adapter
            else "not_configured"
        )
        
        return {
            "mode": self.config.mode.value,
            "target": self.config.target.value,
            "adapter_status": adapter_status,
            "global_kill_switch": self.config.global_kill_switch,
            "daily_loss": str(self.daily_loss),
            "execution_count": len(self.execution_history),
        }
