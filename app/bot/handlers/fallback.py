"""Ответ на сообщения, которые бот не смог распознать."""

from aiogram import F, Router
from aiogram.types import Message

router = Router(name="fallback")


@router.message(F.text)
async def unknown_message(message: Message) -> None:
    """Подсказывает формат ввода."""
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
