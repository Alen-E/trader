"""Core execution engine with deterministic order generation and fill logic.

Handles:
- Deterministic order ID generation (UUID5 or hash-based)
- Risk validation before execution
- Slippage and fee application
- Ledger recording with atomic updates
- Position tracking and PnL calculation
- Exactly-once fill semantics (idempotency)
"""

import logging
import uuid
from decimal import Decimal
from typing import Optional, Dict, Tuple
from datetime import datetime

from .models import Order, OrderStatus, Side, Position, FillEvent
from .slippage import SlippageModel
from .fees import FeeModel
from .ledger import Ledger, LedgerEventType
from .risk import RiskManager
from .fill_processor import FillProcessor
from .storage import IdempotencyManager
from .exceptions import ExecutionError, RiskViolation

logger = logging.getLogger(__name__)


class ExecutionEngine:
    """Deterministic execution simulator for backtesting and dry-runs.
    
    Orchestrates:
    1. Risk validation
    2. Slippage calculation
    3. Fee calculation
    4. Ledger recording
    5. Position tracking
    6. Exactly-once fill semantics (idempotency)
    """
    
    def __init__(self, config, idempotency_manager: Optional[IdempotencyManager] = None):
        """Initialize execution engine.
        
        Args:
            config: ExecutionConfig instance.
            idempotency_manager: Optional IdempotencyManager for fill deduplication.
        """
        self.config = config
        self.balance = config.starting_balance
        self.position: Optional[Position] = None
        self.positions_history: list = []
        self.ledger = Ledger()
        self.risk = RiskManager(config, self.balance)
        self.cumulative_volume = Decimal("0")
        self.execution_count = 0
        
        # Initialize idempotency
        self.idempotency = idempotency_manager or IdempotencyManager()
        self.fill_processor = FillProcessor(self.idempotency)
        
        logger.info(
            f"ExecutionEngine initialized: "
            f"balance={self.balance}, "
            f"max_risk={config.max_risk_per_trade:.2%}, "
            f"max_positions={config.max_open_positions}, "
            f"idempotency_enabled=true"
        )
        
        self.ledger.record(
            event=LedgerEventType.BALANCE_UPDATE,
            amount=Decimal("0"),
            balance=self.balance,
            description="Initial balance"
        )
    
    def process_fill_event(self, fill_event: FillEvent) -> Tuple[bool, str]:
        """Process an incoming fill event with idempotency enforcement.
        
        CRITICAL: This method implements exactly-once semantics.
        Duplicate fill events are detected and ignored.
        
        Args:
            fill_event: FillEvent to process.
            
        Returns:
            Tuple of (was_processed, reason_or_id)
            - If True: fill was processed, second value is fill_id
            - If False: duplicate detected, state unchanged, second value is reason
        """
        should_process, result_msg = self.fill_processor.process_fill(fill_event)
        
        if not should_process:
            logger.warning(
                f"Fill event rejected as duplicate: {result_msg}. "
                f"Balance and position remain UNCHANGED."
            )
            return False, result_msg
        
        # Fill is valid, update state
        fee = Decimal("0")  # Could be configurable
        new_balance = self.fill_processor.apply_fill_to_balance(
            self.balance, fill_event, fee
        )
        
        self.balance = new_balance
        self.risk.update_balance(self.balance)
        
        # Record in ledger
        self.ledger.record(
            event=LedgerEventType.TRADE_EXECUTED,
            amount=fill_event.notional_value,
            balance=self.balance,
            description=f"Fill executed: order_id={fill_event.order_id}, "
                       f"fill_id={fill_event.fill_id}, qty={fill_event.filled_quantity}",
            order_id=fill_event.order_id
        )
        
        if fee > Decimal("0"):
            self.ledger.record(
                event=LedgerEventType.FEE_CHARGED,
                amount=-fee,
                balance=self.balance,
                description=f"Fee for fill {fill_event.fill_id}",
                order_id=fill_event.order_id
            )
        
        logger.info(
            f"Fill event processed successfully: fill_id={fill_event.fill_id}, "
            f"order_id={fill_event.order_id}, new_balance={self.balance}"
        )
        
        return True, result_msg
    
    def get_idempotency_status(self) -> dict:
        """Get idempotency tracking status.
        
        Returns:
            Dict with idempotency statistics and invariant validation.
        """
        return self.fill_processor.validate_fill_idempotency()
    

        """Execute trade with full risk management and deterministic fills.
        
        Args:
            action: BUY, SELL, or HOLD.
            candle: Dict with at least 'close' key.
            
        Returns:
            Order object with fill details or rejection reason.
        """
        try:
            if action not in ("BUY", "SELL", "HOLD"):
                raise ExecutionError(f"Invalid action: {action}")
            
            if action == "HOLD":
                logger.debug("HOLD order - returning NOOP")
                return Order(
                order_id=None,
                side=None,
                price=Decimal("0"),
                quantity=Decimal("0"),
                fee=Decimal("0"),
                slippage=Decimal("0"),
                status=OrderStatus.NOOP,
                timestamp=datetime.utcnow(),
                fill_id=None,
                exchange_trade_id=None,
                is_duplicate=False
            )
            
            if "close" not in candle:
                raise ExecutionError("Candle missing 'close' field")
            
            market_price = Decimal(str(candle["close"]))
            if market_price <= 0:
                raise ExecutionError(f"Invalid market price: {market_price}")
            
            side = Side.BUY if action == "BUY" else Side.SELL
            
            execution_price = SlippageModel.apply(
                market_price,
                self.config.slippage_bps,
                side.value
            )
            slippage_amount = SlippageModel.calculate_slippage_amount(
                market_price, execution_price, side.value
            )
            
            max_trade_size = self.risk.get_max_trade_size()
            notional = max_trade_size
            quantity = notional / execution_price
            
            self.risk.validate_trade(notional)
            
            fee = FeeModel.calculate(
                notional,
                self.config.taker_fee_rate,
                self.cumulative_volume,
                use_tiers=True
            )
            
            total_cost = notional + fee
            
            if total_cost > self.balance:
                raise RiskViolation(
                    f"Insufficient balance: {total_cost} > {self.balance}"
                )
            
            order_id = self._generate_order_id(
                side, market_price, quantity, datetime.utcnow()
            )
            
            self.balance -= total_cost
            self.cumulative_volume += notional
            self.execution_count += 1
            
            self.risk.update_balance(self.balance)
            
            self.ledger.record(
                event=LedgerEventType.TRADE_EXECUTED,
                amount=-total_cost,
                balance=self.balance,
                description=f"{side.value} {quantity:.8f} @ {execution_price:.8f}",
                order_id=order_id
            )
            self.ledger.record(
                event=LedgerEventType.FEE_CHARGED,
                amount=-fee,
                balance=self.balance,
                description=f"Fee for order {order_id}",
                order_id=order_id
            )
            
            self.position = Position(
                position_id=order_id,
                side=side,
                entry_price=execution_price,
                quantity=quantity,
                notional=notional,
                created_at=datetime.utcnow()
            )
            self.positions_history.append(self.position)
            self.ledger.record(
                event=LedgerEventType.POSITION_OPENED,
                amount=notional,
                balance=self.balance,
                description=f"Position {order_id} opened",
                order_id=order_id
            )
            
            logger.info(
                f"Trade executed: {side.value} {quantity:.8f} @ {execution_price:.8f} "
                f"(fee: {fee:.8f}, slippage: {slippage_amount:.8f})"
            )
            
            return Order(
                order_id=order_id,
                side=side,
                price=execution_price,
                quantity=quantity,
                fee=fee,
                slippage=slippage_amount,
                status=OrderStatus.FILLED,
                timestamp=datetime.utcnow(),
                notional=notional,
                fill_id=order_id,  # Use order_id as fill_id for deterministic fills
                exchange_trade_id=None,
                is_duplicate=False
            )
        
        except RiskViolation as e:
            logger.warning(f"Trade rejected - Risk: {str(e)}")
            self.ledger.record(
                event=LedgerEventType.TRADE_REJECTED,
                amount=Decimal("0"),
                balance=self.balance,
                description=str(e)
            )
            return Order(
                order_id=None,
                side=None,
                price=Decimal("0"),
                quantity=Decimal("0"),
                fee=Decimal("0"),
                slippage=Decimal("0"),
                status=OrderStatus.REJECTED,
                reason=str(e),
                timestamp=datetime.utcnow(),
                fill_id=None,
                exchange_trade_id=None,
                is_duplicate=False
            )
        
        except ExecutionError as e:
            logger.error(f"Execution error: {str(e)}")
            raise
    
    def _generate_order_id(self,
                         side: Side,
                         price: Decimal,
                         quantity: Decimal,
                         timestamp: datetime) -> str:
        """Generate deterministic order ID."""
        if self.config.order_id_deterministic:
            hash_input = (
                f"{side.value}|{price}|{quantity}|"
                f"{timestamp.isoformat()}|{self.execution_count}"
            )
            return str(uuid.uuid5(uuid.NAMESPACE_DNS, hash_input))
        else:
            return str(uuid.uuid4())
    
    def get_balance(self) -> Decimal:
        """Get current portfolio balance."""
        return self.balance
    
    def get_position(self) -> Optional[Position]:
        """Get current open position."""
        return self.position
    
    def get_statistics(self) -> Dict:
        """Get execution statistics."""
        trades = self.ledger.get_trades()
        rejections = self.ledger.get_rejections()
        
        return {
            "current_balance": self.balance,
            "starting_balance": self.config.starting_balance,
            "drawdown": float(self.risk.get_drawdown()),
            "trades_executed": len(trades),
            "trades_rejected": len(rejections),
            "total_fees": float(self.ledger.get_total_fees()),
            "total_volume": float(self.cumulative_volume),
            "open_position": self.position is not None,
            "position_count": len(self.positions_history)
        }
    
    def get_ledger_entries(self) -> list:
        """Get all ledger entries."""
        return self.ledger.entries
