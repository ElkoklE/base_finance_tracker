"""Команды отчётности: баланс и статистика."""

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import BTN_BALANCE, BTN_STATS
from app.db.models import User
from app.services.dates import parse_month
from app.services.formatting import render_balance, render_month
from app.services.reports import build_balance_report, build_month_report

router = Router(name="reports")


@router.message(Command("balance"))
@router.message(F.text == BTN_BALANCE)
async def cmd_balance(message: Message, session: AsyncSession, user: User) -> None:
    """Показывает текущий баланс и итоги месяца."""
    report = await build_balance_report(session, user.id)
    await message.answer(render_balance(report))


@router.message(Command("stats"))
async def cmd_stats(
    message: Message, command: CommandObject, session: AsyncSession, user: User
) -> None:
    """Статистика за месяц: `/stats` или `/stats 2026-08`."""
    try:
        year, month = parse_month(command.args)
    except ValueError as error:
        await message.answer(f"⚠️ {error}")
        return

    report = await build_month_report(session, user.id, year, month)
    await message.answer(render_month(report))


@router.message(F.text == BTN_STATS)
async def btn_stats(message: Message, session: AsyncSession, user: User) -> None:
    """Кнопка «Статистика» — текущий месяц."""
    year, month = parse_month(None)
    report = await build_month_report(session, user.id, year, month)
    await message.answer(render_month(report))
