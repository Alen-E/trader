from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict

class Settings(BaseSettings):
    SERVICE_NAME: str = "data_service"
    ENV: str = Field(..., pattern="^(dev|staging|prod)$")
    DATASET: str = "btcusdt"
    DATA_VERSION: str = "v1"

    model_config = ConfigDict(env_file=".env")

settings = Settings()
