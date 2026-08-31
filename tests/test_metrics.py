"""Тесты продуктовых метрик и проверки MVP-гипотезы."""

from datetime import datetime, timedelta
from decimal import Decimal

from app.db.models import Event
from app.db.repository import add_operation, get_or_create_user
from app.services.metrics import build_metrics
from app.services.tracking import OPERATION_ADDED, PARSE_FAILED

NOW = datetime(2026, 8, 30, 12, 0)
HABIT_USER = 1
CASUAL_USER = 2
SILENT_USER = 3


def _ago(days: float) -> datetime:
    """Момент времени за `days` дней до фиксированного «сейчас»."""
    return NOW - timedelta(days=days)


async def _seed(session) -> None:
    """Три пользователя: с привычкой, разовый и не начавший вести учёт."""
    for user_id, registered in (
        (HABIT_USER, _ago(20)),
        (CASUAL_USER, _ago(10)),
        (SILENT_USER, _ago(2)),
    ):
        user = await get_or_create_user(session, user_id, f"user{user_id}")
        user.created_at = registered

    # 5 операций в 3 разных дня в течение первой недели — критерий привычки
    for moment in (_ago(20), _ago(20) + timedelta(hours=2), _ago(20) + timedelta(hours=5)):
        await add_operation(session, HABIT_USER, Decimal("-100"), "продукты", created_at=moment)
    await add_operation(session, HABIT_USER, Decimal("-200"), "такси", created_at=_ago(19))
    await add_operation(session, HABIT_USER, Decimal("50000"), "зарплата", created_at=_ago(18))

    await add_operation(session, CASUAL_USER, Decimal("-300"), "кафе", created_at=_ago(10))

    events = [
        *([Event(user_id=HABIT_USER, name=OPERATION_ADDED, created_at=_ago(19))] * 1),
        Event(user_id=HABIT_USER, name="command:balance", created_at=_ago(19)),
        Event(user_id=HABIT_USER, name=PARSE_FAILED, created_at=_ago(19)),
        Event(user_id=CASUAL_USER, name=OPERATION_ADDED, created_at=_ago(10)),
        Event(user_id=CASUAL_USER, name=OPERATION_ADDED, created_at=_ago(10)),
        Event(user_id=CASUAL_USER, name=OPERATION_ADDED, created_at=_ago(10)),
    ]
    session.add_all(events)
    await session.commit()


async def test_activation(session):
    await _seed(session)

    report = await build_metrics(session, days=30, now=NOW)

    assert report.users_total == 3
    assert report.users_activated == 2
    assert report.activation_rate == round(2 / 3, 3)
    assert report.operations_total == 6


async def test_habit_rate_is_main_hypothesis_metric(session):
    await _seed(session)

    report = await build_metrics(session, days=30, now=NOW)

    assert report.habit_users == 1
    assert report.habit_rate == 0.5
    assert report.habit_cohort_mature == 2


async def test_retention(session):
    await _seed(session)

    report = await build_metrics(session, days=30, now=NOW)

    assert report.retention_d1 == 0.5
    assert report.retention_d7 == 0.5


async def test_parse_error_and_reports_usage(session):
    await _seed(session)

    report = await build_metrics(session, days=30, now=NOW)

    assert report.parse_failed == 1
    assert report.parse_error_rate == 0.2
    assert report.reports_usage_rate == 0.5


async def test_hypothesis_verdict(session):
    await _seed(session)

    report = await build_metrics(session, days=30, now=NOW)

    # привычка 50% при цели 30%, но ошибки ввода 20% при пороге 10%
    assert report.hypothesis_confirmed is False


async def test_empty_database_does_not_break(session):
    report = await build_metrics(session, days=30, now=NOW)

    assert report.users_total == 0
    assert report.activation_rate is None
    assert report.parse_error_rate is None
    assert report.hypothesis_confirmed is False


async def test_metrics_endpoint(client):
    response = await client.post(
        "/api/v1/users/777/operations/text", json={"text": "+100 премия"}
    )
    assert response.status_code == 201

    metrics = await client.get("/api/v1/metrics", params={"days": 7})

    assert metrics.status_code == 200
    body = metrics.json()
    assert body["users_total"] == 1
    assert body["operations_total"] == 1
    assert body["hypothesis_confirmed"] is False
