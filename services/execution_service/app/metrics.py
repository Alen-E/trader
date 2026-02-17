"""Prometheus metrics collection for Execution Service."""

try:
    from prometheus_client import Counter, Gauge, Histogram, Info
except ImportError:
    # Mock metrics if prometheus_client not available
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def inc(self, amt=1): pass
    
    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def set(self, value): pass
        def inc(self, amt=1): pass
    
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def labels(self, **kwargs): return self
        def observe(self, value): pass
    
    class Info:
        def __init__(self, *args, **kwargs): pass
        def info(self, labels): pass


TRADES_EXECUTED = Counter(
    'trades_executed_total',
    'Total number of executed trades',
    ['side']
)

TRADES_REJECTED = Counter(
    'trades_rejected_total',
    'Total number of rejected trades',
    ['reason']
)

VOLUME_TRADED = Counter(
    'volume_traded_total',
    'Total trading volume',
    ['side']
)

FEES_COLLECTED = Counter(
    'fees_collected_total',
    'Total fees collected',
    ['type']
)

CURRENT_BALANCE = Gauge(
    'current_balance',
    'Current portfolio balance'
)

PEAK_BALANCE = Gauge(
    'peak_balance',
    'Peak portfolio balance'
)

MAX_DRAWDOWN = Gauge(
    'max_drawdown',
    'Maximum drawdown percentage'
)

REALIZED_PNL = Gauge(
    'realized_pnl',
    'Realized profit and loss'
)

UNREALIZED_PNL = Gauge(
    'unrealized_pnl',
    'Unrealized profit and loss'
)

OPEN_POSITIONS = Gauge(
    'open_positions',
    'Number of open positions'
)

POSITION_SIZE = Gauge(
    'position_size_average',
    'Average position size'
)

SLIPPAGE_DISTRIBUTION = Histogram(
    'slippage_bps',
    'Slippage distribution in basis points',
    ['side']
)

EXECUTION_TIME_MS = Histogram(
    'execution_time_ms',
    'Trade execution time in milliseconds'
)

ORDER_LATENCY_US = Histogram(
    'order_latency_us',
    'Order processing latency in microseconds'
)

SERVICE_INFO = Info(
    'execution_service_info',
    'Service information'
)


class MetricsCollector:
    """Centralized metrics collection interface."""
    
    @staticmethod
    def record_trade_executed(side: str, notional: float, fee: float, slippage_bps: float) -> None:
        """Record executed trade execution.
        
        Args:
            side: Trade side (BUY or SELL).
            notional: Trade notional value.
            fee: Fee paid.
            slippage_bps: Slippage in basis points.
        """
        TRADES_EXECUTED.labels(side=side).inc()
        VOLUME_TRADED.labels(side=side).inc(float(notional))
        FEES_COLLECTED.labels(type="taker").inc(float(fee))
        SLIPPAGE_DISTRIBUTION.labels(side=side).observe(float(slippage_bps))
    
    @staticmethod
    def record_trade_rejected(reason: str) -> None:
        """Record rejected trade execution.
        
        Args:
            reason: Rejection reason (RiskViolation, InsufficientBalance, etc).
        """
        TRADES_REJECTED.labels(reason=reason).inc()
    
    @staticmethod
    def update_balance_metrics(current: float, peak: float) -> None:
        """Update balance-related metrics.
        
        Args:
            current: Current portfolio balance.
            peak: Peak portfolio balance.
        """
        CURRENT_BALANCE.set(float(current))
        PEAK_BALANCE.set(float(peak))
        
        if peak > 0:
            drawdown = (peak - current) / peak
            MAX_DRAWDOWN.set(float(drawdown))
    
    @staticmethod
    def update_pnl_metrics(realized: float, unrealized: float) -> None:
        """Update PnL metrics.
        
        Args:
            realized: Total realized PnL.
            unrealized: Total unrealized PnL.
        """
        REALIZED_PNL.set(float(realized))
        UNREALIZED_PNL.set(float(unrealized))
    
    @staticmethod
    def update_position_metrics(open_count: int, avg_size: float) -> None:
        """Update position-related metrics.
        
        Args:
            open_count: Number of open positions.
            avg_size: Average position size.
        """
        OPEN_POSITIONS.set(open_count)
        POSITION_SIZE.set(float(avg_size))
    
    @staticmethod
    def record_execution_time(execution_time_ms: float) -> None:
        """Record trade execution time.
        
        Args:
            execution_time_ms: Execution time in milliseconds.
        """
        EXECUTION_TIME_MS.observe(execution_time_ms)
    
    @staticmethod
    def record_order_latency(latency_us: float) -> None:
        """Record order processing latency.
        
        Args:
            latency_us: Latency in microseconds.
        """
        ORDER_LATENCY_US.observe(latency_us)
    
    @staticmethod
    def initialize(version: str = "1.0.0", environment: str = "production") -> None:
        """Initialize service info metric.
        
        Args:
            version: Service version.
            environment: Environment (production, staging, backtest).
        """
        SERVICE_INFO.info({"version": version, "environment": environment})
