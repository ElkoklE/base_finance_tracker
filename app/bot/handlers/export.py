"""Команда выгрузки операций в CSV."""

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import BufferedInputFile, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import BTN_EXPORT
from app.db.models import User
from app.services.dates import month_title, parse_month
from app.services.export import build_filename, export_operations

router = Router(name="export")


async def _send_export(
    message: Message,
    session: AsyncSession,
    user: User,
    year: int | None = None,
    month: int | None = None,
) -> None:
    """Формирует и отправляет CSV-файл пользователю."""
    content, rows = await export_operations(session, user.id, year=year, month=month)
    period = month_title(year, month) if year and month else "всё время"

    if rows == 0:
        await message.answer(f"За {period} операций не найдено.")
        return

    document = BufferedInputFile(content, filename=build_filename(year, month))
    await message.answer_document(
        document, caption=f"📤 Выгрузка за {period}: {rows} операц. в CSV"
    )


@router.message(Command("export"))
async def cmd_export(
    message: Message, command: CommandObject, session: AsyncSession, user: User
) -> None:
    """Выгрузка: `/export` — всё, `/export 2026-08` — за месяц."""
    if not command.args or command.args.strip().lower() in {"all", "всё", "все"}:
        await _send_export(message, session, user)
        return

    try:
        year, month = parse_month(command.args)
    except ValueError as error:
        await message.answer(f"⚠️ {error}")
        return

    await _send_export(message, session, user, year=year, month=month)


@router.message(F.text == BTN_EXPORT)
async def btn_export(message: Message, session: AsyncSession, user: User) -> None:
    """Кнопка «Экспорт» — текущий месяц."""
    year, month = parse_month(None)
    await _send_export(message, session, user, year=year, month=month)
