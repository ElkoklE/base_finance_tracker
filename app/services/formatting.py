"""Форматирование сумм и операций для сообщений бота."""

from decimal import Decimal
from html import escape
from typing import TYPE_CHECKING

from app.config import settings
from app.db.models import Operation
from app.services.dates import to_local

if TYPE_CHECKING:
    from app.services.reports import BalanceReport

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


def render_balance(report: "BalanceReport") -> str:
    """Текст ответа на команду /balance."""
    icon = "📈" if report.balance >= 0 else "📉"
    return (
        f"{icon} <b>Баланс: {format_amount(report.balance)}</b>\n\n"
        f"За всё время\n"
        f"  Доходы: {format_amount(report.income)}\n"
        f"  Расходы: {format_amount(report.expense)}\n"
        f"  Операций: {report.operations}\n\n"
        f"Текущий месяц ({report.month})\n"
        f"  Доходы: {format_amount(report.month_income)}\n"
        f"  Расходы: {format_amount(report.month_expense)}"
    )
