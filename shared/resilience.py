"""
Resilience patterns for chaos-resistant applications.

Implements:
- Exponential backoff retry logic
- Circuit breaker pattern
- Graceful degradation
- Idempotent request handling
"""

import logging
import asyncio
import time
from typing import Callable, Any, Optional, Type, Tuple
from enum import Enum
from functools import wraps
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Working normally
    OPEN = "open"      # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


class RetryConfig:
    """Configuration for exponential backoff retries."""
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 0.5,
        max_delay: float = 30.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_exceptions: Tuple[Type[Exception], ...] = (Exception,)
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for attempt number."""
        delay = min(
            self.initial_delay * (self.exponential_base ** attempt),
            self.max_delay
        )
        
        if self.jitter:
            import random
            delay *= (0.5 + random.random())
        
        return delay


def retry_async(config: Optional[RetryConfig] = None):
    """
    Async decorator for exponential backoff retry.
    
    Example:
        @retry_async(RetryConfig(max_retries=3))
        async def call_external_api():
            ...
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(config.max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except config.retryable_exceptions as e:
                    last_exception = e
                    
                    if attempt < config.max_retries:
                        delay = config.get_delay(attempt)
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{config.max_retries + 1}), "
                            f"retrying in {delay:.2f}s: {e}"
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            f"{func.__name__} failed after {config.max_retries + 1} attempts: {e}"
                        )
            
            raise last_exception
        
        return wrapper
    return decorator


def retry_sync(config: Optional[RetryConfig] = None):
    """
    Sync decorator for exponential backoff retry.
    
    Example:
        @retry_sync(RetryConfig(max_retries=3))
        def call_external_api():
            ...
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(config.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except config.retryable_exceptions as e:
                    last_exception = e
                    
                    if attempt < config.max_retries:
                        delay = config.get_delay(attempt)
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{config.max_retries + 1}), "
                            f"retrying in {delay:.2f}s: {e}"
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"{func.__name__} failed after {config.max_retries + 1} attempts: {e}"
                        )
            
            raise last_exception
        
        return wrapper
    return decorator


class CircuitBreaker:
    """
    Circuit breaker pattern for fault tolerance.
    
    States:
    - CLOSED: Normal operation
    - OPEN: Failures detected, reject requests
    - HALF_OPEN: Testing if service recovered
    
    Example:
        breaker = CircuitBreaker(max_failures=5, timeout=60)
        
        @breaker.call
        async def external_api_call():
            ...
    """
    
    def __init__(
        self,
        max_failures: int = 5,
        timeout_seconds: int = 60,
        success_threshold: int = 2
    ):
        self.max_failures = max_failures
        self.timeout_seconds = timeout_seconds
        self.success_threshold = success_threshold
        
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = CircuitState.CLOSED
    
    def _should_attempt_reset(self) -> bool:
        """Check if we should attempt to reset the circuit."""
        if self.state == CircuitState.OPEN:
            elapsed = datetime.utcnow() - self.last_failure_time
            if elapsed > timedelta(seconds=self.timeout_seconds):
                logger.info("Circuit breaker: attempting to reset")
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
                return True
        return self.state != CircuitState.OPEN
    
    def call(self, func: Callable) -> Callable:
        """Wrap function with circuit breaker."""
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not self._should_attempt_reset():
                raise Exception(
                    f"Circuit breaker OPEN - service temporarily unavailable"
                )
            
            try:
                result = await func(*args, **kwargs)
                self._on_success()
                return result
            except Exception as e:
                self._on_failure()
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not self._should_attempt_reset():
                raise Exception(
                    f"Circuit breaker OPEN - service temporarily unavailable"
                )
            
            try:
                result = func(*args, **kwargs)
                self._on_success()
                return result
            except Exception as e:
                self._on_failure()
                raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    def _on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                logger.info("Circuit breaker: recovered, closing circuit")
                self.state = CircuitState.CLOSED
                self.success_count = 0
    
    def _on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.max_failures:
            logger.error(
                f"Circuit breaker: opening circuit after {self.failure_count} failures"
            )
            self.state = CircuitState.OPEN
            self.failure_count = 0
    
    def get_status(self) -> dict:
        """Get circuit breaker status."""
        return {
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None
        }


class IdempotentOrderProcessor:
    """
    Process orders idempotently to prevent duplicates.
    
    Uses request ID + operation signature to detect and skip duplicates.
    """
    
    def __init__(self, ttl_seconds: int = 3600):
        self.processed_requests = {}
        self.ttl_seconds = ttl_seconds
    
    def _cleanup_expired(self):
        """Remove expired entries."""
        now = time.time()
        expired = [
            rid for rid, (_, ts) in self.processed_requests.items()
            if now - ts > self.ttl_seconds
        ]
        for rid in expired:
            del self.processed_requests[rid]
    
    def is_duplicate(self, request_id: str) -> bool:
        """Check if request has been processed before."""
        self._cleanup_expired()
        return request_id in self.processed_requests
    
    def mark_processed(self, request_id: str, result: Any) -> None:
        """Mark request as processed."""
        self.processed_requests[request_id] = (result, time.time())
    
    def get_cached_result(self, request_id: str) -> Optional[Any]:
        """Get cached result if available."""
        self._cleanup_expired()
        if request_id in self.processed_requests:
            return self.processed_requests[request_id][0]
        return None
    
    async def process_idempotent(
        self,
        request_id: str,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Process function idempotently.
        
        If same request_id called again, return cached result.
        """
        # Check for duplicate
        cached = self.get_cached_result(request_id)
        if cached:
            logger.info(f"Returning cached result for request {request_id}")
            return cached
        
        # Process new request
        if asyncio.iscoroutinefunction(func):
            result = await func(*args, **kwargs)
        else:
            result = func(*args, **kwargs)
        
        # Cache result
        self.mark_processed(request_id, result)
        return result


class GracefulShutdownHandler:
    """Handle graceful shutdown of services."""
    
    def __init__(self, timeout_seconds: int = 30):
        self.timeout_seconds = timeout_seconds
        self.pending_requests = 0
        self.shutdown_initiated = False
    
    def increment_request(self):
        """Increment pending request count."""
        if self.shutdown_initiated:
            raise Exception("Service is shutting down")
        self.pending_requests += 1
    
    def decrement_request(self):
        """Decrement pending request count."""
        self.pending_requests -= 1
    
    async def wait_for_shutdown(self):
        """Wait for all pending requests to complete."""
        logger.info("Initiated graceful shutdown")
        self.shutdown_initiated = True
        
        start_time = time.time()
        while self.pending_requests > 0:
            if time.time() - start_time > self.timeout_seconds:
                logger.warning(
                    f"Timeout waiting for {self.pending_requests} requests to complete"
                )
                break
            
            logger.info(f"Waiting for {self.pending_requests} requests to complete...")
            await asyncio.sleep(1)
        
        logger.info("Graceful shutdown completed")
