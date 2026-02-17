from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict

class Settings(BaseSettings):
    SERVICE_NAME: str = Field(default="health_service")
    ENV: str = Field(default="dev", pattern="^(dev|staging|prod)$")
    VERSION: str = "1.0.0"

    model_config = ConfigDict(env_file=".env")

settings = Settings()
