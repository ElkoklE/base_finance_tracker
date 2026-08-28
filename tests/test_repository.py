"""Тесты CRUD-слоя и агрегатов."""

from datetime import datetime
from decimal import Decimal

from app.db.repository import (
    add_operation,
    count_operations,
    delete_operation,
    get_balance,
    get_category_totals,
    get_operation,
    get_or_create_user,
    get_totals,
    list_operations,
    update_operation,
)
from tests.conftest import USER_ID


async def _fill(session) -> None:
    """Наполняет базу типовым набором операций."""
    await get_or_create_user(session, USER_ID, "tester", "Тест Тестов")
    await add_operation(
        session, USER_ID, Decimal("50000.00"), "зарплата", created_at=datetime(2026, 8, 5)
    )
    await add_operation(
        session, USER_ID, Decimal("-1200.50"), "продукты", created_at=datetime(2026, 8, 10)
    )
    await add_operation(
        session, USER_ID, Decimal("-800.00"), "продукты", created_at=datetime(2026, 8, 12)
    )
    await add_operation(
        session, USER_ID, Decimal("-3000.00"), "аренда", created_at=datetime(2026, 7, 3)
    )
    await session.commit()


async def test_get_or_create_user_is_idempotent(session):
    first = await get_or_create_user(session, USER_ID, "tester", "Тест")
    second = await get_or_create_user(session, USER_ID, "renamed", "Тест")

    assert first.id == second.id == USER_ID
    assert second.username == "renamed"


async def test_balance_and_totals(session):
    await _fill(session)

    assert await get_balance(session, USER_ID) == Decimal("44999.50")

    totals = await get_totals(session, USER_ID)
    assert totals.income == Decimal("50000.00")
    assert totals.expense == Decimal("5000.50")
    assert totals.balance == Decimal("44999.50")


async def test_totals_for_period(session):
    await _fill(session)

    totals = await get_totals(
        session, USER_ID, start=datetime(2026, 8, 1), end=datetime(2026, 9, 1)
    )

    assert totals.income == Decimal("50000.00")
    assert totals.expense == Decimal("2000.50")
    assert await count_operations(
        session, USER_ID, start=datetime(2026, 8, 1), end=datetime(2026, 9, 1)
    ) == 3


async def test_category_totals_sorted(session):
    await _fill(session)

    categories = await get_category_totals(session, USER_ID, income=False)

    assert [item.category for item in categories] == ["аренда", "продукты"]
    assert categories[1].total == Decimal("2000.50")
    assert categories[1].count == 2


async def test_list_operations_order_and_paging(session):
    await _fill(session)

    newest = await list_operations(session, USER_ID, limit=2)
    assert [operation.category for operation in newest] == ["продукты", "продукты"]

    oldest = await list_operations(session, USER_ID, limit=1, ascending=True)
    assert oldest[0].category == "аренда"


async def test_update_and_delete_operation(session):
    await _fill(session)
    operation = (await list_operations(session, USER_ID, limit=1))[0]

    updated = await update_operation(
        session, operation.id, USER_ID, amount=Decimal("-900.00"), category="еда"
    )
    assert updated is not None
    assert updated.amount == Decimal("-900.00")
    assert updated.category == "еда"

    assert await delete_operation(session, operation.id, USER_ID) is True
    assert await get_operation(session, operation.id, USER_ID) is None


async def test_foreign_user_cannot_touch_operation(session):
    await _fill(session)
    operation = (await list_operations(session, USER_ID, limit=1))[0]

    assert await get_operation(session, operation.id, user_id=999) is None
    assert await delete_operation(session, operation.id, user_id=999) is False
