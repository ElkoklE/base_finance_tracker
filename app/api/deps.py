"""Зависимости FastAPI: сессия БД и проверка ключа доступа."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.session import get_session


async def get_db() -> AsyncIterator[AsyncSession]:
    """Отдаёт сессию БД на время запроса."""
    async with get_session() as session:
        yield session


async def verify_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """Проверяет заголовок X-API-Key, если ключ задан в настройках."""
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный API-ключ"
        )


SessionDep = Annotated[AsyncSession, Depends(get_db)]
