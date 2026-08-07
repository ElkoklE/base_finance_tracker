"""Базовый класс моделей SQLAlchemy."""

from datetime import datetime, timezone

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Общий декларативный базовый класс."""


def utcnow() -> datetime:
    """Текущее время в UTC без таймзоны — единый формат хранения."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
