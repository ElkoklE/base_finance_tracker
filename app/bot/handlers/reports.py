"""Команды отчётности: баланс и статистика."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import BTN_BALANCE
from app.db.models import User
from app.services.formatting import render_balance
from app.services.reports import build_balance_report

router = Router(name="reports")


@router.message(Command("balance"))
@router.message(F.text == BTN_BALANCE)
async def cmd_balance(message: Message, session: AsyncSession, user: User) -> None:
    """Показывает текущий баланс и итоги месяца."""
    report = await build_balance_report(session, user.id)
    await message.answer(render_balance(report))
