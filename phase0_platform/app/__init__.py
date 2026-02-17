"""Phase 0 Platform - Shared Infrastructure for All Services"""

__version__ = "0.1.0"

from .core.config import get_config, Config
from .core.exceptions import (
    PlatformError,
    ConfigError,
    ValidationError,
    SecurityError,
    DependencyError,
    TimeoutError,
    AuthenticationError,
)
from .core.logging import get_logger, configure_logging
from .core.security import (
    extract_api_key,
    validate_api_key,
    sign_payload,
    verify_signature,
)
from .utils.time import (
    get_current_time_utc,
    get_current_timestamp_ms,
    get_current_timestamp_s,
    utc_iso8601,
    set_clock_provider,
    reset_clock,
)
from .utils.ids import (
    generate_request_id,
    generate_correlation_id,
    generate_transaction_id,
    is_valid_uuid,
)
from .utils.hashing import hash_sha256, hash_payload

__all__ = [
    # Config
    "get_config",
    "Config",
    # Exceptions
    "PlatformError",
    "ConfigError",
    "ValidationError",
    "SecurityError",
    "DependencyError",
    "TimeoutError",
    "AuthenticationError",
    # Logging
    "get_logger",
    "configure_logging",
    # Security
    "extract_api_key",
    "validate_api_key",
    "sign_payload",
    "verify_signature",
    # Time
    "get_current_time_utc",
    "get_current_timestamp_ms",
    "get_current_timestamp_s",
    "utc_iso8601",
    "set_clock_provider",
    "reset_clock",
    # IDs
    "generate_request_id",
    "generate_correlation_id",
    "generate_transaction_id",
    "is_valid_uuid",
    # Hashing
    "hash_sha256",
    "hash_payload",
]
