"""Продуктовые метрики для проверки MVP-гипотезы.

Гипотеза: запись операции одним сообщением поможет пользователям вести учёт
регулярно. Подтверждением считаем долю пользователей, дошедших до привычки
(не меньше 5 операций в 3 разных дня за первую неделю), при доле ошибок
ввода ниже 10%.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from statistics import median

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.models import Event, Operation, User
from app.services.tracking import OPERATION_ADDED, PARSE_FAILED, REPORT_EVENTS

# Критерий привычки и целевые значения гипотезы
HABIT_MIN_OPERATIONS = 5
HABIT_MIN_DAYS = 3
HABIT_WINDOW_DAYS = 7
TARGET_HABIT_RATE = 0.30
TARGET_PARSE_ERROR_RATE = 0.10

DEFAULT_PERIOD_DAYS = 30
TOP_LIMIT = 5


def _share(part: int, whole: int) -> float | None:
    """Доля part от whole, округлённая до трёх знаков; None при пустом знаменателе."""
    return round(part / whole, 3) if whole else None


@dataclass(slots=True)
class MetricsReport:
    """Сводка метрик за период."""

    generated_at: datetime
    period_days: int

    users_total: int = 0
    users_new: int = 0
    users_activated: int = 0
    activation_rate: float | None = None
    median_minutes_to_first: float | None = None

    dau: int = 0
    wau: int = 0

    operations_total: int = 0
    operations_period: int = 0
    operations_per_active_user: float | None = None

    retention_d1: float | None = None
    retention_d7: float | None = None

    habit_rate: float | None = None
    habit_users: int = 0
    habit_cohort_mature: int = 0

    parse_error_rate: float | None = None
    parse_failed: int = 0

    reports_usage_rate: float | None = None

    top_events: list[tuple[str, int]] = field(default_factory=list)
    top_categories: list[tuple[str, int]] = field(default_factory=list)

    @property
    def hypothesis_confirmed(self) -> bool:
        """Гипотеза считается подтверждённой при достижении обоих порогов."""
        return (
            self.habit_rate is not None
            and self.habit_rate >= TARGET_HABIT_RATE
            and self.parse_error_rate is not None
            and self.parse_error_rate <= TARGET_PARSE_ERROR_RATE
        )


async def build_metrics(
    session: AsyncSession, days: int = DEFAULT_PERIOD_DAYS, now: datetime | None = None
) -> MetricsReport:
    """Считает метрики по пользователям, операциям и событиям."""
    now = now or utcnow()
    period_start = now - timedelta(days=days)
    report = MetricsReport(generated_at=now, period_days=days)

    users = (await session.execute(select(User.id, User.created_at))).all()
    operations = (
        await session.execute(
            select(Operation.user_id, Operation.created_at, Operation.category)
        )
    ).all()
    events = (
        await session.execute(select(Event.user_id, Event.name, Event.created_at))
    ).all()

    report.users_total = len(users)
    report.users_new = sum(1 for _, created in users if created >= period_start)
    report.operations_total = len(operations)

    first_operation: dict[int, datetime] = {}
    active_days: dict[int, set[date]] = defaultdict(set)
    operations_by_user: dict[int, list[datetime]] = defaultdict(list)

    for user_id, created, category in operations:
        operations_by_user[user_id].append(created)
        active_days[user_id].add(created.date())
        if user_id not in first_operation or created < first_operation[user_id]:
            first_operation[user_id] = created
        if created >= period_start:
            report.operations_period += 1
            report.top_categories.append((category, 1))

    report.top_categories = Counter(
        category for category, _ in report.top_categories
    ).most_common(TOP_LIMIT)

    _fill_activation(report, users, first_operation)
    _fill_activity(report, now, operations, events)
    _fill_retention(report, now, active_days)
    _fill_habit(report, now, first_operation, operations_by_user)
    _fill_events(report, period_start, events, first_operation)

    return report


def _fill_activation(report: MetricsReport, users, first_operation) -> None:  # noqa: ANN001
    """Активация: доля дошедших до первой операции и скорость первого шага."""
    report.users_activated = len(first_operation)
    report.activation_rate = _share(report.users_activated, report.users_total)

    delays = [
        (first_operation[user_id] - created).total_seconds() / 60
        for user_id, created in users
        if user_id in first_operation and first_operation[user_id] >= created
    ]
    if delays:
        report.median_minutes_to_first = round(median(delays), 1)


def _fill_activity(report: MetricsReport, now, operations, events) -> None:  # noqa: ANN001
    """DAU/WAU по любым действиям и среднее число операций на активного."""
    touches = [(user_id, created) for user_id, created, _ in operations]
    touches += [(user_id, created) for user_id, _, created in events]

    day_ago, week_ago = now - timedelta(days=1), now - timedelta(days=7)
    report.dau = len({user_id for user_id, created in touches if created >= day_ago})
    report.wau = len({user_id for user_id, created in touches if created >= week_ago})

    active_in_period = {
        user_id
        for user_id, created, _ in operations
        if created >= now - timedelta(days=report.period_days)
    }
    if active_in_period:
        report.operations_per_active_user = round(
            report.operations_period / len(active_in_period), 2
        )


def _fill_retention(report: MetricsReport, now, active_days) -> None:  # noqa: ANN001
    """Возврат на следующий день и в течение недели после первой операции."""
    today = now.date()
    d1_cohort = d1_returned = d7_cohort = d7_returned = 0

    for days_set in active_days.values():
        first_day = min(days_set)
        if (today - first_day).days >= 1:
            d1_cohort += 1
            d1_returned += first_day + timedelta(days=1) in days_set
        if (today - first_day).days >= HABIT_WINDOW_DAYS:
            d7_cohort += 1
            d7_returned += any(
                first_day + timedelta(days=offset) in days_set
                for offset in range(1, HABIT_WINDOW_DAYS + 1)
            )

    report.retention_d1 = _share(d1_returned, d1_cohort)
    report.retention_d7 = _share(d7_returned, d7_cohort)


def _fill_habit(report: MetricsReport, now, first_operation, operations_by_user) -> None:  # noqa: ANN001
    """Главная метрика: доля дошедших до регулярного ведения учёта."""
    for user_id, first in first_operation.items():
        window_end = first + timedelta(days=HABIT_WINDOW_DAYS)
        in_window = [
            created for created in operations_by_user[user_id] if created < window_end
        ]
        reached = (
            len(in_window) >= HABIT_MIN_OPERATIONS
            and len({created.date() for created in in_window}) >= HABIT_MIN_DAYS
        )
        report.habit_users += reached
        report.habit_cohort_mature += now >= window_end

    report.habit_rate = _share(report.habit_users, report.users_activated)


def _fill_events(report: MetricsReport, period_start, events, first_operation) -> None:  # noqa: ANN001
    """Ошибки ввода и интерес к отчётам по событиям за период."""
    period_events = [
        (user_id, name) for user_id, name, created in events if created >= period_start
    ]
    counter = Counter(name for _, name in period_events)

    report.parse_failed = counter[PARSE_FAILED]
    attempts = counter[PARSE_FAILED] + counter[OPERATION_ADDED]
    report.parse_error_rate = _share(counter[PARSE_FAILED], attempts)

    readers = {user_id for user_id, name in period_events if name in REPORT_EVENTS}
    report.reports_usage_rate = _share(len(readers), len(first_operation))
    report.top_events = counter.most_common(TOP_LIMIT * 2)
