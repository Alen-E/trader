"""Dashboard Service Configuration."""

import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    # Server
    SERVER_HOST: str = os.getenv("SERVER_HOST", "0.0.0.0")
    SERVER_PORT: int = int(os.getenv("SERVER_PORT", 8007))
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://user:password@localhost:5432/ai_trader"
    )
    
    # Authentication
    JWT_SECRET: str = os.getenv("JWT_SECRET", "your-super-secret-key")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    
    # CORS
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    CORS_ORIGINS: list = [
        "localhost:3000",
        "127.0.0.1:3000",
        os.getenv("FRONTEND_URL", "http://localhost:3000")
    ]
    
    # Service Discovery
    WALLET_SERVICE_URL: str = os.getenv("WALLET_SERVICE_URL", "http://localhost:8001")
    ACCOUNTING_SERVICE_URL: str = os.getenv("ACCOUNTING_SERVICE_URL", "http://localhost:8002")
    FEE_SERVICE_URL: str = os.getenv("FEE_SERVICE_URL", "http://localhost:8003")
    STRATEGY_SERVICE_URL: str = os.getenv("STRATEGY_SERVICE_URL", "http://localhost:8004")
    EXECUTION_SERVICE_URL: str = os.getenv("EXECUTION_SERVICE_URL", "http://localhost:8005")
    RISK_SERVICE_URL: str = os.getenv("RISK_SERVICE_URL", "http://localhost:8006")
    
    # Features
    ENABLE_STRATEGY_CONTROL: bool = os.getenv("ENABLE_STRATEGY_CONTROL", "true").lower() == "true"
    ENABLE_ADVANCED_ANALYTICS: bool = os.getenv("ENABLE_ADVANCED_ANALYTICS", "true").lower() == "true"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
