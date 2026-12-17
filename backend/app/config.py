from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "postgresql+psycopg://earthsentinel:earthsentinel@localhost:55432/earthsentinel"
    redis_url: str = "redis://localhost:56379/0"
    jwt_secret: str = "dev-only-secret-change-me-before-deploying"
    access_token_minutes: int = 15
    refresh_token_days: int = 14
    cors_origins: str = "http://localhost:5173,http://localhost:8080"
    task_mode: str = "inline"  # inline (threads) | celery | request (serverless hosting)
    default_role: str = "researcher"
    max_region_km2: float = 2500.0
    s3_endpoint: str = ""  # empty = store artifacts on local disk
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket: str = "earthsentinel"
    artifact_dir: str = "data/artifacts"
    sentry_dsn: str = ""
    # Daily by default so a serverless database (e.g. Neon) can stay suspended.
    monitor_interval_seconds: int = 86400

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        """Accept provider connection strings (postgresql://...) as given."""
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    def check(self) -> None:
        if self.environment == "production" and (
                self.jwt_secret.startswith("dev-only") or len(self.jwt_secret) < 32):
            raise RuntimeError("Set a strong JWT_SECRET (32+ chars) in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()
