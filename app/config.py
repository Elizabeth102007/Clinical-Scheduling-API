from pathlib import Path
from functools import lru_cache
from enum import Enum
from pydantic import PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

# .parent is the app/ directory
# .parent.parent is the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
class EnvEnum(str, Enum):
    DEV = "development"
    PROD = "production"
    TEST = "testing"

class Settings(BaseSettings):
    APP_NAME: str = "Clinical Scheduling API"
    ENVIRONMENT: EnvEnum=EnvEnum.DEV

    DATABASE_URL:PostgresDsn
    API_KEY: SecretStr
    DB_POOL_SIZE: int = 5          
    DB_MAX_OVERFLOW: int = 10 
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: Literal["text", "json"] = "text"

    model_config= SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    return settings

