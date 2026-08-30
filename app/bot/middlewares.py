"""Middleware: сессия БД и автоматическая регистрация пользователя."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from aiogram.types import User as TelegramUser

from app.bot.keyboards import BTN_BALANCE, BTN_EXPORT, BTN_HELP, BTN_LAST, BTN_STATS
from app.db.repository import get_or_create_user
from app.db.session import get_session
from app.services.tracking import track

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


BUTTON_EVENTS = {
    BTN_BALANCE: "button:balance",
    BTN_STATS: "button:stats",
    BTN_LAST: "button:last",
    BTN_EXPORT: "button:export",
    BTN_HELP: "button:help",
}


def event_name(event: TelegramObject) -> str | None:
    """Определяет имя события по апдейту; None — событие не интересно."""
    if isinstance(event, CallbackQuery):
        return "callback:" + (event.data or "").split(":", maxsplit=1)[0]

    if isinstance(event, Message) and event.text:
        text = event.text.strip()
        if text.startswith("/"):
            command = text[1:].split(maxsplit=1)[0].split("@")[0].lower()
            return f"command:{command}"
        return BUTTON_EVENTS.get(text)

    return None


class MetricsMiddleware(BaseMiddleware):
    """Пишет события команд и кнопок; операции хендлеры трекают сами."""

    async def __call__(
        self, handler: Handler, event: TelegramObject, data: dict[str, Any]
    ) -> Any:
        user = data.get("user")
        name = event_name(event)
        if user is not None and name is not None:
            await track(data["session"], user.id, name)
        return await handler(event, data)
