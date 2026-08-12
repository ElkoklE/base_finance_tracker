"""Разбор текстовых команд вида `+5000 зарплата` или `-1200 продукты`."""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

DEFAULT_CATEGORY = "прочее"
MAX_AMOUNT = Decimal("1000000000")
CATEGORY_MAX_LEN = 64
COMMENT_MAX_LEN = 255

_OPERATION_RE = re.compile(
    r"""^
    (?P<sign>[+-])\s*
    (?P<amount>\d[\d\s ]*(?:[.,]\d{1,2})?)
    (?:\s+(?P<rest>.+))?
    $""",
    re.VERBOSE | re.DOTALL,
)
_QUANT = Decimal("0.01")


class ParseError(ValueError):
    """Текст не удалось разобрать как операцию."""


@dataclass(frozen=True, slots=True)
class ParsedOperation:
    """Результат разбора: сумма со знаком, категория и комментарий."""

    amount: Decimal
    category: str
    comment: str | None = None

    @property
    def is_income(self) -> bool:
        return self.amount > 0


def looks_like_operation(text: str) -> bool:
    """Быстрая проверка, что сообщение похоже на операцию."""
    return bool(_OPERATION_RE.match(text.strip()))


def parse_operation(text: str) -> ParsedOperation:
    """Разбирает строку операции.

    Примеры:
        `+5000 зарплата` -> доход 5000.00, категория «зарплата»
        `-1200,50 продукты пятёрочка` -> расход 1200.50, комментарий «пятёрочка»
    """
    cleaned = text.strip()
    if not cleaned:
        raise ParseError("Пустое сообщение — отправьте, например, `-1200 продукты`.")

    match = _OPERATION_RE.match(cleaned)
    if match is None:
        raise ParseError(
            "Не удалось разобрать операцию. Формат: `+5000 зарплата` или `-1200 продукты`."
        )

    amount = _parse_amount(match.group("amount"))
    if match.group("sign") == "-":
        amount = -amount

    category, comment = _split_rest(match.group("rest"))
    return ParsedOperation(amount=amount, category=category, comment=comment)


def _parse_amount(raw: str) -> Decimal:
    """Приводит сумму к Decimal с двумя знаками после запятой."""
    normalized = raw.replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        amount = Decimal(normalized).quantize(_QUANT, rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:  # pragma: no cover — отсекается регуляркой
        raise ParseError(f"Некорректная сумма: {raw!r}.") from exc

    if amount <= 0:
        raise ParseError("Сумма должна быть больше нуля.")
    if amount >= MAX_AMOUNT:
        raise ParseError("Слишком большая сумма.")
    return amount


def _split_rest(rest: str | None) -> tuple[str, str | None]:
    """Делит хвост сообщения на категорию (первое слово) и комментарий."""
    if not rest or not rest.strip():
        return DEFAULT_CATEGORY, None

    parts = rest.strip().split(maxsplit=1)
    category = normalize_category(parts[0])
    comment = parts[1].strip()[:COMMENT_MAX_LEN] if len(parts) > 1 else None
    return category, comment or None


def normalize_category(value: str) -> str:
    """Приводит категорию к единому виду: нижний регистр без лишних символов."""
    category = value.strip().strip(".,;:!?\"'()").lower()
    category = re.sub(r"\s+", " ", category)
    return category[:CATEGORY_MAX_LEN] or DEFAULT_CATEGORY
