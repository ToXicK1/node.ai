from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ai-infra-control-plane"
    database_url: str = "postgresql+psycopg://control_plane:control_plane@postgres:5432/control_plane"
    log_level: str = "INFO"
    offline_after_seconds: int = Field(default=30, ge=1)
    degraded_cpu_percent: float = Field(default=90.0, ge=0, le=100)
    degraded_memory_percent: float = Field(default=90.0, ge=0, le=100)
    degraded_disk_percent: float = Field(default=90.0, ge=0, le=100)
    degraded_gpu_temperature_celsius: float = Field(default=85.0, ge=0)

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql"):
            raise ValueError("Only PostgreSQL database is supported for the Control Plane.")
        return value

    model_config = SettingsConfigDict(env_file=".env", env_prefix="CONTROL_PLANE_")


@lru_cache
def get_settings() -> Settings:
    return Settings()

