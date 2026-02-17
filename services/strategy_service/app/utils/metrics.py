"""Prometheus metrics for Strategy Service."""
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry


# Create custom registry
registry = CollectorRegistry()

# Counters
signals_generated = Counter(
    'strategy_signals_generated_total',
    'Total signals generated',
    ['signal_type', 'regime'],
    registry=registry
)

signals_rejected = Counter(
    'strategy_signals_rejected_total',
    'Total signals rejected',
    ['reason'],
    registry=registry
)

# Histograms
signal_processing_time = Histogram(
    'strategy_processing_seconds',
    'Time to process signal generation',
    registry=registry
)

confidence_score = Histogram(
    'strategy_confidence_score',
    'Distribution of confidence scores',
    registry=registry
)

signal_strength_histogram = Histogram(
    'strategy_signal_strength',
    'Distribution of signal strengths',
    registry=registry
)

# Gauges
active_cooldown = Gauge(
    'strategy_active_cooldown',
    'Whether cooldown is currently active',
    registry=registry
)

signals_per_hour = Gauge(
    'strategy_signals_per_hour_count',
    'Number of signals in current hour',
    registry=registry
)

signals_per_day = Gauge(
    'strategy_signals_per_day_count',
    'Number of signals in current day',
    registry=registry
)


def reset_metrics() -> None:
    """Reset all metrics (useful for testing)."""
    signals_generated._metrics.clear()
    signals_rejected._metrics.clear()