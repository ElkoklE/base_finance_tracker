"""Ответ на сообщения, которые бот не смог распознать."""

from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.services.tracking import PARSE_FAILED, track

router = Router(name="fallback")


@router.message(F.text)
async def unknown_message(message: Message, session: AsyncSession, user: User) -> None:
    """Подсказывает формат ввода и фиксирует непонятый текст."""
    await track(session, user.id, PARSE_FAILED, message.text)
    await message.answer(
        "Не понял сообщение 🤔\n"
        "Отправьте операцию в формате <code>+5000 зарплата</code> "
        "или <code>-1200 продукты</code>.\n"
        "Список команд — /help"
    )


@router.message()
async def unsupported_content(message: Message) -> None:
    """Реагирует на нетекстовые сообщения."""
    await message.answer("Я работаю только с текстовыми командами. Подсказка — /help")
