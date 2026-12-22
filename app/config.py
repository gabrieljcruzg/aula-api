"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://aula:aula@localhost:5432/aula"
    jwt_secret: str = "change-me-in-production"
    jwt_minutes: int = 60 * 8
    # Students scanned after this local time are marked as "late".
    late_after: str = "07:15"


@lru_cache
def get_settings() -> Settings:
    return Settings()
