"""Configuration for execution service."""

from pydantic_settings import BaseSettings
from pydantic import field_validator, ConfigDict


class ExecutionServiceConfig(BaseSettings):
    """Execution service configuration."""

    # Service
    SERVICE_NAME: str = "execution-service"
    ENVIRONMENT: str = "dev"
    LOG_LEVEL: str = "INFO"
    TIMEZONE: str = "UTC"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8002  # Updated to match docker-compose.yml (was 8003)

    # Execution
    EXECUTION_MODE: str = "PAPER"  # PAPER or LIVE
    ENABLE_LIVE_TRADING: bool = False

    # Paper Broker
    PAPER_SLIPPAGE_BPS: float = 5.0  # 0.05%
    PAPER_FEES_BPS: float = 2.5  # 0.025%
    PAPER_LATENCY_MS: float = 50.0
    PAPER_REJECTION_RATE: float = 0.01  # 1%

    # Account
    INITIAL_BALANCE: float = 100000.0
    MAX_POSITION_SIZE: float = 100.0
    MAX_LEVERAGE: float = 1.0

    # Storage
    DATABASE_URL: str = "sqlite:///./execution_service.db"
    STORAGE_PATH: str = "/tmp/execution_service"

    # API
    API_KEY_HEADER_NAME: str = "X-API-Key"

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        frozen=True,
    )

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment."""
        if v not in ["dev", "staging", "prod"]:
            raise ValueError("ENVIRONMENT must be dev, staging, or prod")
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        if v not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL")
        return v

    @field_validator("TIMEZONE")
    @classmethod
    def validate_timezone(cls, v: str) -> str:
        """Validate timezone is UTC only."""
        if v != "UTC":
            raise ValueError("TIMEZONE must be UTC")
        return v

    @field_validator("EXECUTION_MODE")
    @classmethod
    def validate_execution_mode(cls, v: str) -> str:
        """Validate execution mode."""
        if v not in ["PAPER", "LIVE"]:
            raise ValueError("EXECUTION_MODE must be PAPER or LIVE")
        return v

    @field_validator("PORT")
    @classmethod
    def validate_port(cls, v: int) -> int:
        """Validate port number."""
        if not 1024 <= v <= 65535:
            raise ValueError("PORT must be between 1024 and 65535")
        return v

    @field_validator("PAPER_SLIPPAGE_BPS")
    @classmethod
    def validate_slippage(cls, v: float) -> float:
        """Validate slippage."""
        if v < 0:
            raise ValueError("PAPER_SLIPPAGE_BPS must be non-negative")
        return v

    @field_validator("PAPER_FEES_BPS")
    @classmethod
    def validate_fees(cls, v: float) -> float:
        """Validate fees."""
        if v < 0:
            raise ValueError("PAPER_FEES_BPS must be non-negative")
        return v


config = ExecutionServiceConfig()
