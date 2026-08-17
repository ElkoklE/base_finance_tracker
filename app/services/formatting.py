"""Форматирование сумм и операций для сообщений бота."""

from decimal import Decimal
from html import escape

from app.config import settings
from app.db.models import Operation
from app.services.dates import to_local

CURRENCY_SIGNS = {"RUB": "₽", "USD": "$", "EUR": "€", "KZT": "₸"}
NBSP = " "


def currency_sign() -> str:
    """Знак валюты из настроек."""
    return CURRENCY_SIGNS.get(settings.currency.upper(), settings.currency)


def format_amount(value: Decimal, signed: bool = False) -> str:
    """Форматирует сумму: `1 200,50 ₽`, при signed — со знаком."""
    quantized = Decimal(value).quantize(Decimal("0.01"))
    sign = "−" if quantized < 0 else ("+" if signed and quantized > 0 else "")
    whole, _, fraction = f"{abs(quantized):.2f}".partition(".")
    grouped = f"{int(whole):,}".replace(",", NBSP)
    tail = "" if fraction == "00" else f",{fraction}"
    return f"{sign}{grouped}{tail}{NBSP}{currency_sign()}"


def format_operation(operation: Operation) -> str:
    """Одна строка списка операций."""
    icon = "🟢" if operation.is_income else "🔴"
    date = to_local(operation.created_at).strftime("%d.%m %H:%M")
    text = f"{icon} <b>{format_amount(operation.amount, signed=True)}</b>"
    text += f" · {escape(operation.category)}"
    if operation.comment:
        text += f" <i>({escape(operation.comment)})</i>"
    return f"{text}\n<code>#{operation.id}</code> · {date}"
