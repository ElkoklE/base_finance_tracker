"""Форматирование сумм и операций для сообщений бота."""

from decimal import Decimal
from html import escape
from typing import TYPE_CHECKING

from app.config import settings
from app.db.models import Operation
from app.services.dates import to_local

if TYPE_CHECKING:
    from app.services.reports import BalanceReport, MonthReport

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


BAR_LENGTH = 10


def _bar(share: Decimal) -> str:
    """Полоска доли категории: `▰▰▰▱▱▱▱▱▱▱`."""
    filled = int((share * BAR_LENGTH).to_integral_value())
    filled = max(0, min(filled, BAR_LENGTH))
    return "▰" * filled + "▱" * (BAR_LENGTH - filled)


def _render_categories(title: str, categories: list, total: Decimal) -> str:
    """Блок статистики по категориям с долями."""
    if not categories:
        return ""

    lines = [f"\n<b>{title}</b>"]
    for item in categories:
        share = (item.total / total) if total else Decimal(0)
        lines.append(
            f"{_bar(share)} {share * 100:.0f}% · {escape(item.category)}"
            f" — {format_amount(item.total)} ({item.count})"
        )
    return "\n".join(lines) + "\n"


def render_month(report: "MonthReport") -> str:
    """Текст ответа на команду /stats."""
    if report.is_empty:
        return f"📊 За {report.title} операций не найдено."

    saldo_icon = "🟢" if report.saldo >= 0 else "🔴"
    text = (
        f"📊 <b>Статистика за {report.title}</b>\n\n"
        f"Доходы: {format_amount(report.income)}\n"
        f"Расходы: {format_amount(report.expense)}\n"
        f"{saldo_icon} Итог: <b>{format_amount(report.saldo, signed=True)}</b>\n"
        f"Операций: {report.operations}\n"
    )
    text += _render_categories("Расходы по категориям", report.top_expenses, report.expense)
    text += _render_categories("Доходы по категориям", report.top_incomes, report.income)
    return text.rstrip()
