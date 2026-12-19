from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RAILGUARD API"
    database_url: str = "sqlite:///./railguard.db"
    jwt_secret: str = "local-development-secret-change-me"
    access_token_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    telemetry_interval_seconds: int = 3
    demo_mode: bool = False
    # Supports running uvicorn from backend/ after keeping the project .env at its root.
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    @field_validator("database_url")
    @classmethod
    def normalise_postgres_url(cls, value: str) -> str:
        # Render supplies postgres:// while this project uses psycopg 3.
        if value.startswith("postgres://"):
            return "postgresql+psycopg://" + value.removeprefix("postgres://")
        if value.startswith("postgresql://"):
            return "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value

    @property
    def origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

