from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "telemetry-agent"
    database_url: str = "sqlite:///./telemetry.db"
    collector_enabled: bool = True
    collector_interval_seconds: int = Field(default=5, ge=1)
    log_level: str = "INFO"
    node_name: str | None = None

    model_config = SettingsConfigDict(env_file=".env", env_prefix="TELEMETRY_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
