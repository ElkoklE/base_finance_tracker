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


MONTH_NAMES = (
    "январь",
    "февраль",
    "март",
    "апрель",
    "май",
    "июнь",
    "июль",
    "август",
    "сентябрь",
    "октябрь",
    "ноябрь",
    "декабрь",
)


def month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    """Границы месяца [начало, следующий месяц) в наивном UTC."""
    start = datetime(year, month, 1, tzinfo=get_tz())
    end = (
        datetime(year + 1, 1, 1, tzinfo=get_tz())
        if month == 12
        else datetime(year, month + 1, 1, tzinfo=get_tz())
    )
    return to_utc(start), to_utc(end)


def parse_month(text: str | None) -> tuple[int, int]:
    """Разбирает `2026-08`, `08.2026` или `8`; без аргумента — текущий месяц."""
    today = now_local()
    if not text or not text.strip():
        return today.year, today.month

    raw = text.strip().replace("/", "-").replace(".", "-")
    parts = [part for part in raw.split("-") if part]

    if len(parts) == 1 and parts[0].isdigit():
        month = int(parts[0])
        year = today.year
    elif len(parts) == 2 and all(part.isdigit() for part in parts):
        first, second = int(parts[0]), int(parts[1])
        year, month = (first, second) if first > 12 else (second, first)
    else:
        raise ValueError("Формат месяца: ГГГГ-ММ, например 2026-08")

    if not 1 <= month <= 12 or not 1970 <= year <= 2100:
        raise ValueError("Некорректный месяц или год")
    return year, month


def month_title(year: int, month: int) -> str:
    """Человекочитаемое название месяца: `август 2026`."""
    return f"{MONTH_NAMES[month - 1]} {year}"
