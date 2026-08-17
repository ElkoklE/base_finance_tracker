"""Middleware: сессия БД и автоматическая регистрация пользователя."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from aiogram.types import User as TelegramUser

from app.db.repository import get_or_create_user
from app.db.session import get_session

Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class DbSessionMiddleware(BaseMiddleware):
    """Открывает сессию БД на время обработки апдейта."""

    async def __call__(
        self, handler: Handler, event: TelegramObject, data: dict[str, Any]
    ) -> Any:
        async with get_session() as session:
            data["session"] = session
            return await handler(event, data)


class AuthMiddleware(BaseMiddleware):
    """Идентифицирует пользователя Telegram и заводит его в БД."""

    async def __call__(
        self, handler: Handler, event: TelegramObject, data: dict[str, Any]
    ) -> Any:
        telegram_user: TelegramUser | None = data.get("event_from_user")
        if telegram_user is not None and not telegram_user.is_bot:
            data["user"] = await get_or_create_user(
                data["session"],
                user_id=telegram_user.id,
                username=telegram_user.username,
                full_name=telegram_user.full_name,
            )
        return await handler(event, data)
