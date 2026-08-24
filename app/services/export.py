"""Выгрузка операций в CSV."""

import csv
import io
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Operation
from app.db.repository import list_operations
from app.services.dates import month_bounds, to_local

CSV_HEADERS = ("id", "дата", "тип", "сумма", "категория", "комментарий")
CSV_DELIMITER = ";"
BOM = "﻿"


def _row(operation: Operation) -> list[str]:
    """Одна строка CSV."""
    return [
        str(operation.id),
        to_local(operation.created_at).strftime("%Y-%m-%d %H:%M:%S"),
        "доход" if operation.is_income else "расход",
        f"{operation.amount:.2f}",
        operation.category,
        operation.comment or "",
    ]


def operations_to_csv(operations: list[Operation]) -> bytes:
    """Собирает CSV-файл с BOM, чтобы Excel корректно открыл кириллицу."""
    buffer = io.StringIO()
    buffer.write(BOM)

    writer = csv.writer(buffer, delimiter=CSV_DELIMITER, lineterminator="\r\n")
    writer.writerow(CSV_HEADERS)
    writer.writerows(_row(operation) for operation in operations)

    return buffer.getvalue().encode("utf-8")


def build_filename(year: int | None = None, month: int | None = None) -> str:
    """Имя файла выгрузки: `finance_2026-08.csv` или `finance_all.csv`."""
    if year is None or month is None:
        return "finance_all.csv"
    return f"finance_{year:04d}-{month:02d}.csv"


async def export_operations(
    session: AsyncSession,
    user_id: int,
    year: int | None = None,
    month: int | None = None,
) -> tuple[bytes, int]:
    """Готовит CSV за месяц или за всё время; возвращает файл и число строк."""
    start: datetime | None = None
    end: datetime | None = None
    if year is not None and month is not None:
        start, end = month_bounds(year, month)

    operations = list(
        await list_operations(
            session, user_id=user_id, limit=None, start=start, end=end, ascending=True
        )
    )
    return operations_to_csv(operations), len(operations)
