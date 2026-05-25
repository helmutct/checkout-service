"""Centralised configuration, loaded once from the environment."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables / .env.

    Defaults are chosen so the service runs with zero configuration. Override
    ``DATABASE_URL`` and ``JWT_SECRET`` in production.
    """

    database_url: str = "sqlite:///./checkout.db"
    jwt_secret: str = "change-me-in-production-please"
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()
