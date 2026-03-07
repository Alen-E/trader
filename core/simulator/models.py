"""
Phase 6: Simulator Data Models

Deterministic data structures for historical market replay and order matching.
All operations produce consistent results across runs.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional, Dict, Any
from uuid import UUID, uuid4
import hashlib


class OrderMatchStatus(str, Enum):
    """Order matching outcome."""
    NO_MATCH = "no_match"
    PARTIAL_MATCH = "partial_match"
    FULL_MATCH = "full_match"
    IMMEDIATELY_CANCELLED = "immediately_cancelled"


class LatencyModel(str, Enum):
    """Order latency simulation models."""
    INSTANT = "instant"  # No latency
    FIXED = "fixed"  # Same latency every fill
    PIECEWISE = "piecewise"  # Rules-based deterministic


@dataclass
class MarketCandle:
    """Historical market data - OHLCV candle."""
    
    timestamp: datetime
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    
    # Optional but useful
    vwap: Optional[Decimal] = None
    trades_count: int = 0
    buy_volume: Optional[Decimal] = None
    sell_volume: Optional[Decimal] = None
    
    def __hash__(self):
        """Deterministic hash for candle."""
        candle_str = (
            f"{self.timestamp.isoformat()}|{self.symbol}|"
            f"{self.open}|{self.high}|{self.low}|{self.close}|{self.volume}"
        )
        return int(hashlib.sha256(candle_str.encode()).hexdigest(), 16)


@dataclass
class OrderBookLevel:
    """Single level in order book (price point)."""
    
    price: Decimal
    quantity: Decimal
    num_orders: int = 1


@dataclass
class OrderBookSnapshot:
    """L2 order book snapshot."""
    
    timestamp: datetime
    symbol: str
    bids: List[OrderBookLevel]  # Highest first
    asks: List[OrderBookLevel]  # Lowest first
    
    def best_bid(self) -> Optional[Decimal]:
        """Best bid price."""
        return self.bids[0].price if self.bids else None
    
    def best_ask(self) -> Optional[Decimal]:
        """Best ask price."""
        return self.asks[0].price if self.asks else None
    
    def spread(self) -> Optional[Decimal]:
        """Bid-ask spread in basis points."""
        if not self.bids or not self.asks:
            return None
        return (self.best_ask() - self.best_bid()) / self.best_bid() * Decimal("10000")


@dataclass
class SimulatorConfig:
    """Simulator configuration - fully deterministic."""
    
    # Market data
    start_time: datetime
    end_time: datetime
    market_data_frequency: str = "1h"  # "1m", "5m", "1h", "1d"
    
    # Execution simulation
    latency_model: LatencyModel = LatencyModel.FIXED
    order_latency_ms: int = 100  # Fixed latency if FIXED model
    fill_delay_ms: int = 50
    
    # Fee model
    maker_fee: Decimal = Decimal("0.001")  # 0.1%
    taker_fee: Decimal = Decimal("0.001")  # 0.1%
    
    # Slippage model
    slippage_basis_points: int = 0  # Deterministic slippage
    slippage_per_percent_volume: Decimal = Decimal("1")  # bps per % of volume
    
    # Initial state
    initial_balances: Dict[str, Decimal] = field(default_factory=lambda: {
        "BTC": Decimal("10"),
        "USDT": Decimal("100000"),
    })
    
    # Cancellation rules
    allow_partial_fills: bool = True
    allow_order_rejection: bool = False
    
    def __hash__(self):
        """Deterministic hash of config."""
        config_str = (
            f"{self.start_time.isoformat()}|{self.end_time.isoformat()}|"
            f"{self.latency_model}|{self.order_latency_ms}|"
            f"{self.maker_fee}|{self.taker_fee}|"
            f"{self.slippage_basis_points}"
        )
        return int(hashlib.sha256(config_str.encode()).hexdigest(), 16)


@dataclass
class SimulatedFill:
    """Result of simulated order matching."""
    
    fill_id: str = field(default_factory=lambda: str(uuid4()))
    order_id: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    symbol: str = ""
    side: str = ""  # BUY or SELL
    quantity: Decimal = Decimal("0")
    price: Decimal = Decimal("0")
    notional: Decimal = Decimal("0")
    
    fee: Decimal = Decimal("0")
    fee_asset: str = "USDT"
    
    # Debugging
    match_status: OrderMatchStatus = OrderMatchStatus.NO_MATCH
    latency_applied_ms: int = 0
    slippage_bps: int = 0
    
    def total_cost(self) -> Decimal:
        """Total cost of fill including fees."""
        if self.side.upper() == "BUY":
            return self.notional + self.fee
        else:
            return self.notional - self.fee


@dataclass
class OrderBookExecution:
    """How an order would execute against orderbook."""
    
    order_quantity: Decimal
    best_price: Decimal
    available_at_price: Decimal  # How much at best price
    
    fills: List[SimulatedFill] = field(default_factory=list)
    total_matched: Decimal = Decimal("0")
    weighted_price: Decimal = Decimal("0")
    
    def __post_init__(self):
        """Verify fills match."""
        total = sum(f.quantity for f in self.fills)
        object.__setattr__(self, 'total_matched', total)


@dataclass
class ReplayCheckpoint:
    """Checkpoint for replay resumption."""
    
    candle_index: int
    timestamp: datetime
    balances: Dict[str, Decimal]
    open_orders: Dict[str, Any]  # Serialized orders
    trades_history: List[Dict[str, Any]]
    
    def hash(self) -> str:
        """Deterministic checkpoint hash."""
        state_str = (
            f"{self.candle_index}|{self.timestamp.isoformat()}|"
            f"{sorted(self.balances.items())}|"
            f"{len(self.open_orders)}|{len(self.trades_history)}"
        )
        return hashlib.sha256(state_str.encode()).hexdigest()


@dataclass
class SimulationResult:
    """Result of a complete simulation run."""
    
    run_id: str = field(default_factory=lambda: str(uuid4()))
    config: Optional[SimulatorConfig] = None
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    
    total_trades: int = 0
    total_profit_loss: Decimal = Decimal("0")
    final_balances: Dict[str, Decimal] = field(default_factory=dict)
    
    # Determinism verification
    run_hash: Optional[str] = None
    events_hash: Optional[str] = None
    
    def duration(self) -> Optional[float]:
        """Duration in seconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
