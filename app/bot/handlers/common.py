"""Команды /start и /help."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.bot.keyboards import BTN_HELP, main_keyboard
from app.db.models import User

router = Router(name="common")

HELP_TEXT = (
    "<b>Как вести учёт</b>\n\n"
    "Просто отправьте сообщение с суммой:\n"
    "• <code>+5000 зарплата</code> — доход\n"
    "• <code>-1200 продукты</code> — расход\n"
    "• <code>-350,50 такси домой</code> — первое слово это категория, "
    "остальное — комментарий\n\n"
    "<b>Команды</b>\n"
    "/balance — текущий баланс\n"
    "/stats [ГГГГ-ММ] — статистика за месяц\n"
    "/last [N] — последние операции\n"
    "/del ID — удалить операцию\n"
    "/export [ГГГГ-ММ] — выгрузка в CSV\n"
    "/help — эта справка"
)


@router.message(CommandStart())
async def cmd_start(message: Message, user: User) -> None:
    """Приветствие и регистрация пользователя."""
    name = user.full_name or "друг"
    await message.answer(
        f"Привет, {name}! 👋\n\n"
        "Я помогу вести личную финансовую отчётность: "
        "записывать доходы и расходы, считать баланс и делать выгрузки.\n\n"
        f"{HELP_TEXT}",
        reply_markup=main_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def cmd_help(message: Message) -> None:
    """Справка по формату команд."""
    await message.answer(HELP_TEXT, reply_markup=main_keyboard())
