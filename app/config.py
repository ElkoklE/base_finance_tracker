"""Конфигурация приложения, читается из переменных окружения."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Настройки бота, базы данных и REST API."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str = Field(default="", description="Токен Telegram-бота")

    database_url: str = Field(default="sqlite+aiosqlite:///./finance.db")
    db_echo: bool = Field(default=False)

    api_host: str = Field(default="127.0.0.1")
    api_port: int = Field(default=8000)
    api_key: str = Field(default="")

    currency: str = Field(default="RUB")
    timezone: str = Field(default="Europe/Moscow")

    log_level: str = Field(default="INFO")


@lru_cache
def get_settings() -> Settings:
    """Возвращает единственный экземпляр настроек."""
    return Settings()


settings = get_settings()
