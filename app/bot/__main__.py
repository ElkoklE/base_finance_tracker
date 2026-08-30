"""Точка входа Telegram-бота."""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from app.bot.handlers import common, export, fallback, operations, reports
from app.bot.middlewares import AuthMiddleware, DbSessionMiddleware, MetricsMiddleware
from app.config import settings
from app.db.session import dispose_db, init_db
from app.logging_setup import setup_logging

logger = logging.getLogger(__name__)

BOT_COMMANDS = [
    BotCommand(command="start", description="Начать работу"),
    BotCommand(command="balance", description="Текущий баланс"),
    BotCommand(command="stats", description="Статистика за месяц"),
    BotCommand(command="last", description="Последние операции"),
    BotCommand(command="del", description="Удалить операцию по ID"),
    BotCommand(command="export", description="Выгрузка в CSV"),
    BotCommand(command="help", description="Справка"),
]


def build_dispatcher() -> Dispatcher:
    """Собирает диспетчер с middleware и роутерами."""
    dispatcher = Dispatcher()

    for observer in (dispatcher.message, dispatcher.callback_query):
        observer.middleware(DbSessionMiddleware())
        observer.middleware(AuthMiddleware())
        observer.middleware(MetricsMiddleware())

    dispatcher.include_router(common.router)
    dispatcher.include_router(operations.router)
    dispatcher.include_router(reports.router)
    dispatcher.include_router(export.router)
    dispatcher.include_router(fallback.router)
    return dispatcher


async def main() -> None:
    """Запускает бота в режиме long polling."""
    setup_logging()
    if not settings.bot_token:
        raise RuntimeError("Не задан BOT_TOKEN — заполните файл .env")

    await init_db()
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = build_dispatcher()

    try:
        await bot.set_my_commands(BOT_COMMANDS)
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Бот запущен")
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await dispose_db()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Выход по сигналу пользователя")
