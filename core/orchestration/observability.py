"""
Observability: Structured logging, metrics, and determinism verification.

Guarantees:
- JSON structured logs
- Per-service metrics
- Event sequence checksums
- Deterministic execution verification
"""

import logging
import json
import hashlib
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from collections import defaultdict

logger = logging.getLogger(__name__)


class LogLevel(str, Enum):
    """Log levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class StructuredLogEntry:
    """Structured log entry."""
    
    timestamp: str
    level: str
    service: str
    operation: str
    message: str
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    duration_ms: Optional[float] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        data = asdict(self)
        return json.dumps(data, default=str)


class StructuredLogger:
    """JSON structured logger for all services."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = logging.getLogger(service_name)
    
    def log(
        self,
        level: LogLevel,
        operation: str,
        message: str,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        duration_ms: Optional[float] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log structured message.
        
        Args:
            level: Log level
            operation: Operation name (e.g., "execute_order")
            message: Log message
            correlation_id: Request correlation ID
            user_id: User ID
            duration_ms: Operation duration in milliseconds
            error: Error message if failed
            metadata: Additional metadata
            
        Returns:
            JSON string of log entry
        """
        entry = StructuredLogEntry(
            timestamp=datetime.now().isoformat(),
            level=level.value,
            service=self.service_name,
            operation=operation,
            message=message,
            correlation_id=correlation_id,
            user_id=user_id,
            duration_ms=duration_ms,
            error=error,
            metadata=metadata or {},
        )
        
        json_str = entry.to_json()
        
        # Log using standard logger
        log_func = getattr(self.logger, level.value.lower())
        log_func(json_str)
        
        return json_str
    
    def debug(self, operation: str, message: str, **kwargs) -> str:
        """Log debug message."""
        return self.log(LogLevel.DEBUG, operation, message, **kwargs)
    
    def info(self, operation: str, message: str, **kwargs) -> str:
        """Log info message."""
        return self.log(LogLevel.INFO, operation, message, **kwargs)
    
    def warning(self, operation: str, message: str, **kwargs) -> str:
        """Log warning message."""
        return self.log(LogLevel.WARNING, operation, message, **kwargs)
    
    def error(self, operation: str, message: str, **kwargs) -> str:
        """Log error message."""
        return self.log(LogLevel.ERROR, operation, message, **kwargs)
    
    def critical(self, operation: str, message: str, **kwargs) -> str:
        """Log critical message."""
        return self.log(LogLevel.CRITICAL, operation, message, **kwargs)


@dataclass
class MetricPoint:
    """Single metric data point."""
    timestamp: datetime
    service: str
    metric_name: str
    value: float
    tags: Dict[str, str] = None


class MetricsCollector:
    """Collect and aggregate metrics per service."""
    
    def __init__(self):
        self.metrics: Dict[str, List[MetricPoint]] = defaultdict(list)
        self.operation_timings: Dict[str, List[float]] = defaultdict(list)
    
    def record_metric(
        self,
        service: str,
        metric_name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None,
    ) -> None:
        """
        Record a metric.
        
        Args:
            service: Service name
            metric_name: Metric name (e.g., "event_count", "latency_ms")
            value: Metric value
            tags: Optional tags (e.g., {"endpoint": "execute_order"})
        """
        key = f"{service}:{metric_name}"
        point = MetricPoint(
            timestamp=datetime.now(),
            service=service,
            metric_name=metric_name,
            value=value,
            tags=tags or {},
        )
        self.metrics[key].append(point)
    
    def record_operation_timing(
        self,
        service: str,
        operation: str,
        duration_ms: float,
    ) -> None:
        """
        Record operation timing.
        
        Args:
            service: Service name
            operation: Operation name
            duration_ms: Duration in milliseconds
        """
        key = f"{service}:{operation}"
        self.operation_timings[key].append(duration_ms)
    
    def get_metric_stats(
        self,
        service: str,
        metric_name: str,
    ) -> Optional[Dict[str, float]]:
        """
        Get statistics for a metric.
        
        Args:
            service: Service name
            metric_name: Metric name
            
        Returns:
            Statistics {count, min, max, avg, p50, p95, p99}
        """
        key = f"{service}:{metric_name}"
        points = self.metrics.get(key, [])
        
        if not points:
            return None
        
        values = [p.value for p in points]
        values_sorted = sorted(values)
        count = len(values)
        
        return {
            "count": count,
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / count,
            "p50": values_sorted[count // 2] if count > 0 else 0,
            "p95": values_sorted[int(count * 0.95)] if count > 0 else 0,
            "p99": values_sorted[int(count * 0.99)] if count > 0 else 0,
        }
    
    def get_operation_stats(
        self,
        service: str,
        operation: str,
    ) -> Optional[Dict[str, float]]:
        """Get timing statistics for operation."""
        key = f"{service}:{operation}"
        timings = self.operation_timings.get(key, [])
        
        if not timings:
            return None
        
        timings_sorted = sorted(timings)
        count = len(timings)
        
        return {
            "count": count,
            "min_ms": min(timings),
            "max_ms": max(timings),
            "avg_ms": sum(timings) / count,
            "p50_ms": timings_sorted[count // 2] if count > 0 else 0,
            "p95_ms": timings_sorted[int(count * 0.95)] if count > 0 else 0,
            "p99_ms": timings_sorted[int(count * 0.99)] if count > 0 else 0,
        }
    
    def get_service_metrics(self, service: str) -> Dict[str, Dict[str, float]]:
        """Get all metrics for a service."""
        results = {}
        for key, points in self.metrics.items():
            if key.startswith(f"{service}:"):
                metric_name = key.split(":", 1)[1]
                stats = self.get_metric_stats(service, metric_name)
                if stats:
                    results[metric_name] = stats
        return results


class DeterminismChecker:
    """Verify deterministic execution via checksums."""
    
    def __init__(self):
        self.event_checksums: Dict[int, str] = {}  # sequence_number -> checksum
        self.execution_checksums: Dict[str, str] = {}  # command_id -> checksum
    
    def compute_event_checksum(self, event_data: Dict[str, Any]) -> str:
        """
        Compute determinism checksum for event.
        
        Args:
            event_data: Event data to hash
            
        Returns:
            SHA256 hex checksum
        """
        # Sort keys for deterministic JSON
        json_str = json.dumps(event_data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()
    
    def record_event_checksum(
        self,
        sequence_number: int,
        event_data: Dict[str, Any],
    ) -> str:
        """
        Record checksum for event during first execution.
        
        Args:
            sequence_number: Event sequence number
            event_data: Event data
            
        Returns:
            Computed checksum
        """
        checksum = self.compute_event_checksum(event_data)
        self.event_checksums[sequence_number] = checksum
        return checksum
    
    def verify_event_checksum(
        self,
        sequence_number: int,
        event_data: Dict[str, Any],
    ) -> bool:
        """
        Verify event checksum during replay.
        
        Args:
            sequence_number: Event sequence number
            event_data: Event data
            
        Returns:
            True if checksum matches (deterministic), False otherwise
        """
        expected = self.event_checksums.get(sequence_number)
        if expected is None:
            return False
        
        actual = self.compute_event_checksum(event_data)
        matches = actual == expected
        
        if not matches:
            logger.error(
                f"Determinism violation at sequence {sequence_number}: "
                f"expected {expected}, got {actual}"
            )
        
        return matches
    
    def record_execution_checksum(
        self,
        command_id: str,
        execution_result: Dict[str, Any],
    ) -> str:
        """
        Record checksum for command execution result.
        
        Args:
            command_id: Command ID
            execution_result: Execution result data
            
        Returns:
            Computed checksum
        """
        checksum = self.compute_event_checksum(execution_result)
        self.execution_checksums[command_id] = checksum
        return checksum
    
    def verify_execution_checksum(
        self,
        command_id: str,
        execution_result: Dict[str, Any],
    ) -> bool:
        """
        Verify execution checksum (for idempotent retries).
        
        Args:
            command_id: Command ID
            execution_result: Execution result data
            
        Returns:
            True if checksum matches
        """
        expected = self.execution_checksums.get(command_id)
        if expected is None:
            return False
        
        actual = self.compute_event_checksum(execution_result)
        return actual == expected
    
    def get_determinism_report(self) -> Dict[str, Any]:
        """Get determinism verification report."""
        return {
            "total_events_verified": len(self.event_checksums),
            "total_executions_verified": len(self.execution_checksums),
            "timestamp": datetime.now().isoformat(),
        }
