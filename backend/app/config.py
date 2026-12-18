"""Конфигурация приложения. Все значения берутся из переменных окружения."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Корневой .env репозитория — тот же файл, что читает Docker Compose и создаёт
# backend/scripts/init_env.py. Затем .env текущего каталога (переопределяет корневой).
# Переменные окружения процесса имеют приоритет над обоими файлами.
_REPO_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Настройки сервиса. Секреты — только через переменные окружения и .env."""

    model_config = SettingsConfigDict(env_file=(_REPO_ENV_FILE, ".env"), env_file_encoding="utf-8", extra="ignore")

    database_url: str = Field(...)
    jwt_secret: str = Field(..., min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
