"""Сбор продуктовых событий для проверки MVP-гипотезы."""

import logging
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Event

logger = logging.getLogger(__name__)

PAYLOAD_MAX_LEN = 255

# Ключевые события гипотезы «ввод одним сообщением дешевле формы»
OPERATION_ADDED: Final = "operation_added"
OPERATION_DELETED: Final = "operation_deleted"
PARSE_FAILED: Final = "parse_failed"

# События интереса к результату
REPORT_EVENTS: Final = frozenset(
    {"command:balance", "command:stats", "command:last", "command:export",
     "button:balance", "button:stats", "button:last", "button:export"}
)


async def track(
    session: AsyncSession, user_id: int | None, name: str, payload: str | None = None
) -> None:
    """Записывает событие; сбор метрик никогда не ломает работу бота."""
    if user_id is None:
        return
    try:
        session.add(
            Event(user_id=user_id, name=name, payload=(payload or None) and payload[:PAYLOAD_MAX_LEN])
        )
        await session.flush()
    except Exception:  # pragma: no cover — метрики не критичны для пользователя
        logger.exception("Не удалось записать событие %s", name)
