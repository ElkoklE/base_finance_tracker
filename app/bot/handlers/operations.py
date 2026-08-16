"""Добавление операций из текстовых сообщений."""

from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import delete_keyboard
from app.db.models import User
from app.db.repository import add_operation, get_balance
from app.services.formatting import format_amount
from app.services.parser import ParseError, looks_like_operation, parse_operation

router = Router(name="operations")


async def _save_and_answer(message: Message, session: AsyncSession, user: User, text: str) -> None:
    """Разбирает текст, сохраняет операцию и отвечает пользователю."""
    try:
        parsed = parse_operation(text)
    except ParseError as error:
        await message.answer(f"⚠️ {error}")
        return

    operation = await add_operation(
        session,
        user_id=user.id,
        amount=parsed.amount,
        category=parsed.category,
        comment=parsed.comment,
    )
    balance = await get_balance(session, user.id)

    title = "Доход записан" if parsed.is_income else "Расход записан"
    answer = (
        f"✅ <b>{title}</b>\n"
        f"Сумма: {format_amount(parsed.amount, signed=True)}\n"
        f"Категория: {escape(parsed.category)}\n"
    )
    if parsed.comment:
        answer += f"Комментарий: {escape(parsed.comment)}\n"
    answer += f"\nБаланс: <b>{format_amount(balance)}</b>"

    await message.answer(answer, reply_markup=delete_keyboard(operation.id))


@router.message(Command("add"))
async def cmd_add(
    message: Message, command: CommandObject, session: AsyncSession, user: User
) -> None:
    """Добавляет операцию командой `/add +5000 зарплата`."""
    if not command.args:
        await message.answer("Формат: <code>/add +5000 зарплата</code>")
        return
    await _save_and_answer(message, session, user, command.args)


@router.message(F.text.func(looks_like_operation))
async def add_from_text(message: Message, session: AsyncSession, user: User) -> None:
    """Добавляет операцию из обычного сообщения вида `-1200 продукты`."""
    await _save_and_answer(message, session, user, message.text)
