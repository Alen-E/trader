"""Configuration management for User Service."""

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres:postgres@postgres:5432/ai_trader",
        description="PostgreSQL database URL"
    )

    # JWT Configuration
    JWT_SECRET_KEY: str = Field(
        default="dev_jwt_secret_key_change_in_production_very_important_for_security",
        description="Secret key for JWT signing"
    )
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    JWT_EXPIRATION_HOURS: int = Field(default=24, description="JWT token expiration in hours")
    JWT_REFRESH_EXPIRATION_DAYS: int = Field(default=30, description="Refresh token expiration in days")

    # Argon2 Configuration
    ARGON2_TIME_COST: int = Field(default=2, description="Argon2 time cost parameter")
    ARGON2_MEMORY_COST: int = Field(default=65536, description="Argon2 memory cost in KB")
    ARGON2_PARALLELISM: int = Field(default=1, description="Argon2 parallelism parameter")

    # Feature Flags
    ENABLE_USER_REGISTRATION: bool = Field(default=True, description="Enable user registration")
    ENABLE_MFA: bool = Field(default=False, description="Enable multi-factor authentication")
    ENABLE_EMAIL_VERIFICATION: bool = Field(default=False, description="Enable email verification")

    # Service Configuration
    SERVICE_NAME: str = Field(default="user_service", description="Service name")
    SERVICE_PORT: int = Field(default=8007, description="Service port")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")

    # Security
    MAX_LOGIN_ATTEMPTS: int = Field(default=5, description="Maximum login attempts before lockout")
    LOGIN_ATTEMPT_RESET_MINUTES: int = Field(default=15, description="Minutes to reset login attempts")

    class Config:
        env_file = ".env"
        case_sensitive = True


# Create global settings instance
settings = Settings()
