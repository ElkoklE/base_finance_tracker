"""CRUD-операции над пользователями и финансовыми записями."""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import Integer, cast, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Operation, User
from app.db.types import from_minor


class Totals(NamedTuple):
    """Свод по доходам и расходам за период."""

    income: Decimal
    expense: Decimal

    @property
    def balance(self) -> Decimal:
        return self.income - self.expense


class CategoryTotal(NamedTuple):
    """Сумма по одной категории."""

    category: str
    total: Decimal
    count: int


def _period(stmt, start: datetime | None, end: datetime | None):  # noqa: ANN001, ANN202
    """Добавляет к запросу ограничение по датам [start, end)."""
    if start is not None:
        stmt = stmt.where(Operation.created_at >= start)
    if end is not None:
        stmt = stmt.where(Operation.created_at < end)
    return stmt


async def get_user(session: AsyncSession, user_id: int) -> User | None:
    """Возвращает пользователя по Telegram ID."""
    return await session.get(User, user_id)


async def get_or_create_user(
    session: AsyncSession,
    user_id: int,
    username: str | None = None,
    full_name: str | None = None,
) -> User:
    """Регистрирует пользователя или обновляет его профиль."""
    user = await session.get(User, user_id)
    if user is None:
        user = User(id=user_id, username=username, full_name=full_name)
        session.add(user)
        await session.flush()
        return user

    if username != user.username or full_name != user.full_name:
        user.username = username
        user.full_name = full_name
        await session.flush()
    return user


async def add_operation(
    session: AsyncSession,
    user_id: int,
    amount: Decimal,
    category: str,
    comment: str | None = None,
    created_at: datetime | None = None,
) -> Operation:
    """Создаёт операцию: сумма со знаком плюс — доход, минус — расход."""
    operation = Operation(
        user_id=user_id,
        amount=amount,
        category=category,
        comment=comment,
    )
    if created_at is not None:
        operation.created_at = created_at
    session.add(operation)
    await session.flush()
    return operation


async def get_operation(
    session: AsyncSession, operation_id: int, user_id: int | None = None
) -> Operation | None:
    """Возвращает операцию, при указании user_id — только свою."""
    operation = await session.get(Operation, operation_id)
    if operation is None or (user_id is not None and operation.user_id != user_id):
        return None
    return operation


async def list_operations(
    session: AsyncSession,
    user_id: int,
    limit: int | None = 10,
    offset: int = 0,
    start: datetime | None = None,
    end: datetime | None = None,
    ascending: bool = False,
) -> Sequence[Operation]:
    """Возвращает операции пользователя; limit=None — без ограничения."""
    stmt = select(Operation).where(Operation.user_id == user_id)
    stmt = _period(stmt, start, end)
    order = (Operation.created_at, Operation.id)
    stmt = stmt.order_by(*(column.asc() if ascending else column.desc() for column in order))
    stmt = stmt.limit(limit).offset(offset)
    result = await session.scalars(stmt)
    return result.all()


async def count_operations(
    session: AsyncSession,
    user_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
) -> int:
    """Считает количество операций пользователя за период."""
    stmt = select(func.count(Operation.id)).where(Operation.user_id == user_id)
    return int(await session.scalar(_period(stmt, start, end)) or 0)


async def update_operation(
    session: AsyncSession,
    operation_id: int,
    user_id: int,
    amount: Decimal | None = None,
    category: str | None = None,
    comment: str | None = None,
) -> Operation | None:
    """Изменяет поля операции, переданные явно."""
    operation = await get_operation(session, operation_id, user_id)
    if operation is None:
        return None
    if amount is not None:
        operation.amount = amount
    if category is not None:
        operation.category = category
    if comment is not None:
        operation.comment = comment
    await session.flush()
    return operation


async def delete_operation(session: AsyncSession, operation_id: int, user_id: int) -> bool:
    """Удаляет операцию пользователя, возвращает признак успеха."""
    stmt = delete(Operation).where(
        Operation.id == operation_id, Operation.user_id == user_id
    )
    result = await session.execute(stmt)
    return bool(result.rowcount)


async def get_balance(session: AsyncSession, user_id: int) -> Decimal:
    """Текущий баланс пользователя."""
    stmt = select(cast(func.coalesce(func.sum(Operation.amount), 0), Integer)).where(
        Operation.user_id == user_id
    )
    return from_minor(await session.scalar(stmt))


async def get_totals(
    session: AsyncSession,
    user_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
) -> Totals:
    """Доходы и расходы за период; расход возвращается положительным числом."""
    def total(condition) -> object:  # noqa: ANN001
        return cast(func.coalesce(func.sum(Operation.amount).filter(condition), 0), Integer)

    stmt = select(
        total(Operation.amount > 0), total(Operation.amount < 0)
    ).where(Operation.user_id == user_id)
    income, expense = (await session.execute(_period(stmt, start, end))).one()
    return Totals(income=from_minor(income), expense=-from_minor(expense))


async def get_category_totals(
    session: AsyncSession,
    user_id: int,
    income: bool,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = 20,
) -> list[CategoryTotal]:
    """Суммы по категориям за период, от больших к меньшим."""
    total = cast(func.coalesce(func.sum(Operation.amount), 0), Integer)
    stmt = select(Operation.category, total, func.count(Operation.id)).where(
        Operation.user_id == user_id,
        Operation.amount > 0 if income else Operation.amount < 0,
    )
    stmt = _period(stmt, start, end).group_by(Operation.category)
    stmt = stmt.order_by(total.desc() if income else total.asc()).limit(limit)

    rows = (await session.execute(stmt)).all()
    sign = 1 if income else -1
    return [
        CategoryTotal(category=category, total=sign * from_minor(value), count=count)
        for category, value, count in rows
    ]
