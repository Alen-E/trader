"""
Feature service metrics and monitoring.

Tracks:
- Execution time
- Feature generation statistics
- Data quality metrics
- Service health
"""

import time
import logging
from typing import Dict, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class FeatureMetrics:
    """Feature generation metrics."""
    
    input_rows: int
    output_rows: int
    warm_up_dropped: int
    feature_count: int
    execution_time_ms: float
    timestamp: str
    version: str = "2.0"
    
    def log(self) -> None:
        """Log metrics."""
        logger.info(
            "Feature generation metrics: "
            "input=%d output=%d dropped=%d features=%d time=%.1fms",
            self.input_rows,
            self.output_rows,
            self.warm_up_dropped,
            self.feature_count,
            self.execution_time_ms
        )
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)


class ExecutionTimer:
    """Context manager for execution timing."""
    
    def __init__(self, operation: str):
        """
        Initialize timer.
        
        Args:
            operation: Operation name for logging
        """
        self.operation = operation
        self.start_time = None
        self.elapsed_ms = None
    
    def __enter__(self):
        """Start timer."""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop timer and log."""
        if self.start_time:
            self.elapsed_ms = (time.time() - self.start_time) * 1000
            logger.debug(
                "%s completed in %.1f ms",
                self.operation,
                self.elapsed_ms
            )
    
    def get_elapsed_ms(self) -> float:
        """Get elapsed time in milliseconds."""
        if self.start_time:
            return (time.time() - self.start_time) * 1000
        return 0.0


class ServiceMetrics:
    """Aggregate service metrics."""
    
    def __init__(self):
        """Initialize metrics."""
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_execution_time_ms = 0.0
        self.last_error: Optional[str] = None
        self.last_error_time: Optional[str] = None
    
    def record_success(self, execution_time_ms: float) -> None:
        """Record successful request."""
        self.total_requests += 1
        self.successful_requests += 1
        self.total_execution_time_ms += execution_time_ms
    
    def record_failure(self, error: str) -> None:
        """Record failed request."""
        self.total_requests += 1
        self.failed_requests += 1
        self.last_error = error
        self.last_error_time = datetime.utcnow().isoformat()
    
    def get_average_execution_time_ms(self) -> float:
        """Get average execution time."""
        if self.successful_requests == 0:
            return 0.0
        return self.total_execution_time_ms / self.successful_requests
    
    def get_success_rate(self) -> float:
        """Get success rate as percentage."""
        if self.total_requests == 0:
            return 100.0
        return (self.successful_requests / self.total_requests) * 100
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "success_rate_percent": self.get_success_rate(),
            "average_execution_time_ms": self.get_average_execution_time_ms(),
            "last_error": self.last_error,
            "last_error_time": self.last_error_time,
        }


# Global metrics instance
service_metrics = ServiceMetrics()
