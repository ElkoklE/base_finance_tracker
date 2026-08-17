"""Работа с датами: перевод между UTC и часовым поясом пользователя."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.config import settings


def get_tz() -> ZoneInfo:
    """Часовой пояс отчётов из настроек, при ошибке — UTC."""
    try:
        return ZoneInfo(settings.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def to_local(value: datetime) -> datetime:
    """Переводит наивное UTC-время из БД в локальное."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(get_tz())


def to_utc(value: datetime) -> datetime:
    """Переводит локальное время в наивный UTC для запросов к БД."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=get_tz())
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def now_local() -> datetime:
    """Текущее локальное время."""
    return datetime.now(get_tz())
