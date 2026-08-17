"""Клавиатуры бота."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

BTN_BALANCE = "💰 Баланс"
BTN_STATS = "📊 Статистика"
BTN_LAST = "🧾 Последние"
BTN_EXPORT = "📤 Экспорт"
BTN_HELP = "ℹ️ Помощь"


def main_keyboard() -> ReplyKeyboardMarkup:
    """Основное меню бота."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_BALANCE), KeyboardButton(text=BTN_STATS)],
            [KeyboardButton(text=BTN_LAST), KeyboardButton(text=BTN_EXPORT)],
            [KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Например: -1200 продукты",
    )


def delete_keyboard(operation_id: int) -> InlineKeyboardMarkup:
    """Кнопка удаления только что добавленной операции."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Удалить", callback_data=f"delete:{operation_id}"
                )
            ]
        ]
    )
