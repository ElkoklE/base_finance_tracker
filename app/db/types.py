"""Пользовательские типы колонок."""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Integer
from sqlalchemy.types import TypeDecorator

CENTS = Decimal("100")
QUANT = Decimal("0.01")


def to_minor(value: Decimal | int | float | str) -> int:
    """Переводит сумму в минорные единицы (копейки)."""
    return int((Decimal(str(value)) * CENTS).to_integral_value(rounding=ROUND_HALF_UP))


def from_minor(value: int | None) -> Decimal:
    """Переводит копейки обратно в рубли."""
    if value is None:
        return Decimal("0.00")
    return (Decimal(value) / CENTS).quantize(QUANT)


class Money(TypeDecorator):
    """Денежная сумма: в БД хранится целым числом копеек, в коде — Decimal.

    Такой подход исключает ошибки округления float и одинаково
    работает и в SQLite, и в PostgreSQL.
    """

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):  # noqa: ANN001, ANN201
        if value is None:
            return None
        return to_minor(value)

    def process_result_value(self, value, dialect):  # noqa: ANN001, ANN201
        if value is None:
            return None
        return from_minor(value)
