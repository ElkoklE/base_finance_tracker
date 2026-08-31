"""Сводка метрик в консоли: `python -m app.metrics_cli [дней]`."""

import asyncio
import sys

from app.db.session import dispose_db, init_db, get_session
from app.services.metrics import (
    DEFAULT_PERIOD_DAYS,
    HABIT_MIN_DAYS,
    HABIT_MIN_OPERATIONS,
    HABIT_WINDOW_DAYS,
    TARGET_HABIT_RATE,
    TARGET_PARSE_ERROR_RATE,
    MetricsReport,
    build_metrics,
)


def _percent(value: float | None) -> str:
    """Доля в процентах или прочерк, если считать не из чего."""
    return "—" if value is None else f"{value * 100:.1f}%"


def render_metrics(report: MetricsReport) -> str:
    """Текстовая сводка для консоли."""
    verdict = "ПОДТВЕРЖДЕНА" if report.hypothesis_confirmed else "не подтверждена"
    lines = [
        f"Метрики за {report.period_days} дн. на {report.generated_at:%Y-%m-%d %H:%M} UTC",
        "",
        "Аудитория",
        f"  Всего пользователей:        {report.users_total}",
        f"  Новых за период:            {report.users_new}",
        f"  DAU / WAU:                  {report.dau} / {report.wau}",
        "",
        "Активация",
        f"  Дошли до первой операции:   {report.users_activated} ({_percent(report.activation_rate)})",
        f"  Медиана до первой, мин:     {report.median_minutes_to_first or '—'}",
        "",
        "Использование",
        f"  Операций всего / за период: {report.operations_total} / {report.operations_period}",
        f"  Операций на активного:      {report.operations_per_active_user or '—'}",
        f"  Смотрят отчёты:             {_percent(report.reports_usage_rate)}",
        "",
        "Удержание",
        f"  Retention D1:               {_percent(report.retention_d1)}",
        f"  Retention D7:               {_percent(report.retention_d7)}",
        "",
        "Проверка гипотезы",
        f"  Привычка (>={HABIT_MIN_OPERATIONS} оп. в >={HABIT_MIN_DAYS} дня за {HABIT_WINDOW_DAYS} дн.): "
        f"{report.habit_users} чел. — {_percent(report.habit_rate)} при цели {_percent(TARGET_HABIT_RATE)}",
        f"  Прожили полную неделю:      {report.habit_cohort_mature} из {report.users_activated}",
        f"  Ошибки ввода:               {report.parse_failed} шт. — {_percent(report.parse_error_rate)} "
        f"при пороге {_percent(TARGET_PARSE_ERROR_RATE)}",
        f"  Итог:                       гипотеза {verdict}",
    ]

    if report.top_categories:
        lines += ["", "Топ категорий"]
        lines += [f"  {name} — {count}" for name, count in report.top_categories]
    if report.top_events:
        lines += ["", "Топ событий"]
        lines += [f"  {name} — {count}" for name, count in report.top_events]

    return "\n".join(lines)


async def main(days: int = DEFAULT_PERIOD_DAYS) -> None:
    """Считает метрики и печатает сводку."""
    await init_db()
    async with get_session() as session:
        print(render_metrics(await build_metrics(session, days=days)))
    await dispose_db()


if __name__ == "__main__":
    period = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PERIOD_DAYS
    asyncio.run(main(period))
