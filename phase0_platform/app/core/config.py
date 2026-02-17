"""
Phase 0 Configuration System

Loads configuration from environment variables and .env files.
Pydantic v2 with strict validation.
Immutable at runtime.
Fails fast on invalid config.
"""

from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .constants import (
    VALID_ENVIRONMENTS,
    VALID_LOG_LEVELS,
    DEFAULT_SERVICE_NAME,
    DEFAULT_ENVIRONMENT,
    DEFAULT_LOG_LEVEL,
    DEFAULT_TIMEZONE,
    DEFAULT_ENABLE_LIVE_TRADING,
    DEFAULT_API_KEY_HEADER,
)
from .exceptions import ConfigError


class Config(BaseSettings):
    """
    Global Phase 0 Configuration.

    Load from:
    1. Environment variables
    2. .env file
    3. Built-in defaults

    Immutable after initialization.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # Ignore unknown env vars
        validate_default=True,
        frozen=True,  # Make immutable
    )

    # Core identity
    SERVICE_NAME: str = Field(
        default=DEFAULT_SERVICE_NAME,
        description="Service name for logging and identification",
    )

    ENVIRONMENT: str = Field(
        default=DEFAULT_ENVIRONMENT,
        description="Environment: dev, staging, prod",
    )

    # Logging
    LOG_LEVEL: str = Field(
        default=DEFAULT_LOG_LEVEL,
        description="Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL",
    )

    # Time
    TIMEZONE: str = Field(
        default=DEFAULT_TIMEZONE,
        description="Timezone (must be UTC)",
    )

    # Trading safety
    ENABLE_LIVE_TRADING: bool = Field(
        default=DEFAULT_ENABLE_LIVE_TRADING,
        description="Enable live trading (default: false)",
    )

    # Security
    API_KEY_HEADER_NAME: str = Field(
        default=DEFAULT_API_KEY_HEADER,
        description="Header name for API key validation",
    )

    API_KEY_SECRET: Optional[str] = Field(
        default=None,
        description="Secret for HMAC signing (optional, for dev/test)",
    )

    # Feature flags
    ENABLE_HEALTH_CHECKS: bool = Field(
        default=True,
        description="Enable /health endpoint",
    )

    ENABLE_METRICS: bool = Field(
        default=True,
        description="Enable metrics collection",
    )

    # Server
    HOST: str = Field(
        default="0.0.0.0",
        description="Host to bind to",
    )

    PORT: int = Field(
        default=8000,
        description="Port to bind to",
    )

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment is one of allowed values."""
        if v not in VALID_ENVIRONMENTS:
            raise ValueError(
                f"ENVIRONMENT must be one of {VALID_ENVIRONMENTS}, got '{v}'"
            )
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of allowed values."""
        if v not in VALID_LOG_LEVELS:
            raise ValueError(
                f"LOG_LEVEL must be one of {VALID_LOG_LEVELS}, got '{v}'"
            )
        return v

    @field_validator("TIMEZONE")
    @classmethod
    def validate_timezone(cls, v: str) -> str:
        """Timezone must be UTC only."""
        if v != "UTC":
            raise ValueError(
                f"TIMEZONE must be 'UTC', got '{v}'. "
                "Phase 0 enforces UTC for all timestamps."
            )
        return v

    @field_validator("PORT")
    @classmethod
    def validate_port(cls, v: int) -> int:
        """Port must be in valid range."""
        if not (1 <= v <= 65535):
            raise ValueError(f"PORT must be 1-65535, got {v}")
        return v

    def __hash__(self) -> int:
        """Config is immutable and hashable."""
        return hash(self.model_dump_json())


# Global config instance
_config: Optional[Config] = None


def get_config() -> Config:
    """
    Get global config instance.

    Returns:
        Config: Loaded and validated config

    Raises:
        ConfigError: If config is invalid
    """
    global _config
    if _config is None:
        try:
            _config = Config()
        except ValueError as e:
            raise ConfigError(
                f"Configuration validation failed: {str(e)}",
                details={"error": str(e)},
            ) from e
    return _config


def reset_config() -> None:
    """
    Reset global config (for testing).

    Use with caution in tests only.
    """
    global _config
    _config = None
