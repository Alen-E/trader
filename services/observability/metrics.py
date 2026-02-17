"""Prometheus metrics collection and exposure."""

import time
from typing import Dict, Optional

from prometheus_client import Counter, Gauge, Histogram, CollectorRegistry


class MetricsCollector:
    """Prometheus metrics collector."""

    def __init__(self, registry: Optional[CollectorRegistry] = None):
        """Initialize metrics collector.

        Args:
            registry: Prometheus CollectorRegistry.
        """
        self.registry = registry or CollectorRegistry()

        # Order metrics
        self.orders_total = Counter(
            "trading_orders_total",
            "Total orders placed",
            ["symbol", "side"],
            registry=self.registry,
        )
        self.orders_per_second = Gauge(
            "trading_orders_per_second",
            "Orders per second",
            registry=self.registry,
        )

        # Trade metrics
        self.trades_total = Counter(
            "trading_trades_total",
            "Total trades executed",
            ["symbol", "side"],
            registry=self.registry,
        )
        self.trades_per_second = Gauge(
            "trading_trades_per_second",
            "Trades per second",
            registry=self.registry,
        )

        # Slippage metrics
        self.slippage_histogram = Histogram(
            "trading_slippage_bps",
            "Slippage in basis points",
            ["symbol"],
            buckets=(1, 5, 10, 25, 50, 100, 250, 500),
            registry=self.registry,
        )

        # Latency metrics
        self.order_latency = Histogram(
            "trading_order_latency_ms",
            "Order latency in milliseconds",
            buckets=(10, 50, 100, 250, 500, 1000, 2500),
            registry=self.registry,
        )

        # PnL metrics
        self.realized_pnl = Gauge(
            "trading_realized_pnl",
            "Realized PnL",
            ["strategy"],
            registry=self.registry,
        )
        self.unrealized_pnl = Gauge(
            "trading_unrealized_pnl",
            "Unrealized PnL",
            ["strategy"],
            registry=self.registry,
        )

        # Risk metrics
        self.portfolio_drawdown = Gauge(
            "trading_portfolio_drawdown",
            "Portfolio drawdown percentage",
            ["strategy"],
            registry=self.registry,
        )
        self.funding_cost = Gauge(
            "trading_funding_cost",
            "Cumulative funding cost",
            ["symbol"],
            registry=self.registry,
        )

        # Risk utilization
        self.risk_utilization = Gauge(
            "trading_risk_utilization",
            "Risk utilization percentage",
            registry=self.registry,
        )

        # Counters
        self._order_count = 0
        self._trade_count = 0
        self._last_timestamp = time.time()

    def record_order(self, symbol: str, side: str) -> None:
        """Record order placement.

        Args:
            symbol: Trading symbol.
            side: Order side (BUY/SELL).
        """
        self.orders_total.labels(symbol=symbol, side=side).inc()
        self._order_count += 1

    def record_trade(self, symbol: str, side: str, slippage_bps: float) -> None:
        """Record trade execution.

        Args:
            symbol: Trading symbol.
            side: Trade side (BUY/SELL).
            slippage_bps: Slippage in basis points.
        """
        self.trades_total.labels(symbol=symbol, side=side).inc()
        self.slippage_histogram.labels(symbol=symbol).observe(slippage_bps)
        self._trade_count += 1

    def record_order_latency(self, latency_ms: float) -> None:
        """Record order latency.

        Args:
            latency_ms: Latency in milliseconds.
        """
        self.order_latency.observe(latency_ms)

    def update_throughput(self) -> None:
        """Update throughput metrics."""
        now = time.time()
        elapsed = now - self._last_timestamp

        if elapsed > 0:
            self.orders_per_second.set(self._order_count / elapsed)
            self.trades_per_second.set(self._trade_count / elapsed)
            self._order_count = 0
            self._trade_count = 0
            self._last_timestamp = now

    def set_pnl(self, strategy: str, realized: float, unrealized: float) -> None:
        """Set PnL metrics.

        Args:
            strategy: Strategy identifier.
            realized: Realized PnL.
            unrealized: Unrealized PnL.
        """
        self.realized_pnl.labels(strategy=strategy).set(realized)
        self.unrealized_pnl.labels(strategy=strategy).set(unrealized)

    def set_drawdown(self, strategy: str, drawdown_pct: float) -> None:
        """Set drawdown metric.

        Args:
            strategy: Strategy identifier.
            drawdown_pct: Drawdown percentage.
        """
        self.portfolio_drawdown.labels(strategy=strategy).set(drawdown_pct)

    def set_funding_cost(self, symbol: str, cost: float) -> None:
        """Set funding cost metric.

        Args:
            symbol: Trading symbol.
            cost: Cumulative funding cost.
        """
        self.funding_cost.labels(symbol=symbol).set(cost)

    def set_risk_utilization(self, utilization_pct: float) -> None:
        """Set risk utilization metric.

        Args:
            utilization_pct: Risk utilization percentage.
        """
        self.risk_utilization.set(utilization_pct)

    def get_metrics_text(self) -> str:
        """Get Prometheus text format metrics.

        Returns:
            Prometheus text format string.
        """
        from prometheus_client import generate_latest

        return generate_latest(self.registry).decode("utf-8")
