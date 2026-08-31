"""Добавление операций из текстовых сообщений."""

from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import BTN_LAST, delete_keyboard
from app.db.models import User
from app.db.repository import (
    add_operation,
    count_operations,
    delete_operation,
    get_balance,
    list_operations,
)
from app.services.formatting import format_amount, format_operation
from app.services.parser import ParseError, looks_like_operation, parse_operation
from app.services.tracking import OPERATION_ADDED, OPERATION_DELETED, PARSE_FAILED, track

router = Router(name="operations")


async def _save_and_answer(message: Message, session: AsyncSession, user: User, text: str) -> None:
    """Разбирает текст, сохраняет операцию и отвечает пользователю."""
    try:
        parsed = parse_operation(text)
    except ParseError as error:
        await track(session, user.id, PARSE_FAILED, text)
        await message.answer(f"⚠️ {error}")
        return

    operation = await add_operation(
        session,
        user_id=user.id,
        amount=parsed.amount,
        category=parsed.category,
        comment=parsed.comment,
    )
    await track(
        session,
        user.id,
        OPERATION_ADDED,
        f"{'income' if parsed.is_income else 'expense'}:{parsed.category}",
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


DEFAULT_LAST_LIMIT = 10
MAX_LAST_LIMIT = 50


async def _send_last(message: Message, session: AsyncSession, user: User, limit: int) -> None:
    """Отправляет последние операции пользователя."""
    operations = await list_operations(session, user_id=user.id, limit=limit)
    if not operations:
        await message.answer("Операций пока нет. Отправьте, например, <code>-1200 продукты</code>")
        return

    lines = [format_operation(operation) for operation in operations]
    total = await count_operations(session, user.id)
    await message.answer(
        f"🧾 <b>Последние операции</b> ({len(operations)} из {total})\n\n"
        + "\n\n".join(lines)
        + "\n\nУдалить операцию: <code>/del ID</code>"
    )


@router.message(Command("last"))
async def cmd_last(
    message: Message, command: CommandObject, session: AsyncSession, user: User
) -> None:
    """Показывает последние операции: `/last 20`."""
    limit = DEFAULT_LAST_LIMIT
    if command.args:
        if not command.args.strip().isdigit():
            await message.answer("Формат: <code>/last 20</code>")
            return
        limit = max(1, min(int(command.args.strip()), MAX_LAST_LIMIT))
    await _send_last(message, session, user, limit)


@router.message(F.text == BTN_LAST)
async def btn_last(message: Message, session: AsyncSession, user: User) -> None:
    """Кнопка «Последние»."""
    await _send_last(message, session, user, DEFAULT_LAST_LIMIT)


@router.message(Command("del"))
async def cmd_delete(
    message: Message, command: CommandObject, session: AsyncSession, user: User
) -> None:
    """Удаляет операцию по идентификатору: `/del 12`."""
    raw = (command.args or "").strip().lstrip("#")
    if not raw.isdigit():
        await message.answer("Формат: <code>/del 12</code> — ID видно в списке /last")
        return

    if not await delete_operation(session, operation_id=int(raw), user_id=user.id):
        await message.answer(f"Операция <code>#{raw}</code> не найдена.")
        return

    await track(session, user.id, OPERATION_DELETED)
    balance = await get_balance(session, user.id)
    await message.answer(
        f"🗑 Операция <code>#{raw}</code> удалена.\nБаланс: <b>{format_amount(balance)}</b>"
    )


@router.callback_query(F.data.startswith("delete:"))
async def callback_delete(
    callback: CallbackQuery, session: AsyncSession, user: User
) -> None:
    """Удаление операции по кнопке под сообщением."""
    operation_id = int(callback.data.split(":", maxsplit=1)[1])
    deleted = await delete_operation(session, operation_id=operation_id, user_id=user.id)
    await callback.answer("Удалено" if deleted else "Операция не найдена")

    if deleted and callback.message:
        await track(session, user.id, OPERATION_DELETED)
        balance = await get_balance(session, user.id)
        await callback.message.edit_text(
            f"🗑 Операция <code>#{operation_id}</code> удалена.\n"
            f"Баланс: <b>{format_amount(balance)}</b>"
        )
