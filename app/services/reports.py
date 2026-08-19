"""Формирование отчётов: баланс и месячная статистика."""

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repository import (
    CategoryTotal,
    count_operations,
    get_balance,
    get_category_totals,
    get_totals,
)
from app.services.dates import month_bounds, month_title, now_local

TOP_CATEGORIES = 5


@dataclass(slots=True)
class BalanceReport:
    """Общий срез по счёту пользователя."""

    balance: Decimal
    income: Decimal
    expense: Decimal
    operations: int
    month_income: Decimal
    month_expense: Decimal
    month: str


@dataclass(slots=True)
class MonthReport:
    """Отчёт за конкретный месяц."""

    year: int
    month: int
    income: Decimal
    expense: Decimal
    operations: int
    top_expenses: list[CategoryTotal] = field(default_factory=list)
    top_incomes: list[CategoryTotal] = field(default_factory=list)

    @property
    def saldo(self) -> Decimal:
        """Разница между доходами и расходами за месяц."""
        return self.income - self.expense

    @property
    def title(self) -> str:
        return month_title(self.year, self.month)

    @property
    def is_empty(self) -> bool:
        return self.operations == 0


async def build_balance_report(session: AsyncSession, user_id: int) -> BalanceReport:
    """Считает общий баланс и показатели текущего месяца."""
    today = now_local()
    start, end = month_bounds(today.year, today.month)

    totals = await get_totals(session, user_id)
    month_totals = await get_totals(session, user_id, start=start, end=end)

    return BalanceReport(
        balance=await get_balance(session, user_id),
        income=totals.income,
        expense=totals.expense,
        operations=await count_operations(session, user_id),
        month_income=month_totals.income,
        month_expense=month_totals.expense,
        month=month_title(today.year, today.month),
    )


async def build_month_report(
    session: AsyncSession, user_id: int, year: int, month: int
) -> MonthReport:
    """Собирает статистику за месяц с разбивкой по категориям."""
    start, end = month_bounds(year, month)
    totals = await get_totals(session, user_id, start=start, end=end)

    return MonthReport(
        year=year,
        month=month,
        income=totals.income,
        expense=totals.expense,
        operations=await count_operations(session, user_id, start=start, end=end),
        top_expenses=await get_category_totals(
            session, user_id, income=False, start=start, end=end, limit=TOP_CATEGORIES
        ),
        top_incomes=await get_category_totals(
            session, user_id, income=True, start=start, end=end, limit=TOP_CATEGORIES
        ),
    )
