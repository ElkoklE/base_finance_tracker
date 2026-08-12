"""Тесты разбора текстовых команд."""

from decimal import Decimal

import pytest

from app.services.parser import (
    DEFAULT_CATEGORY,
    ParseError,
    looks_like_operation,
    normalize_category,
    parse_operation,
)


@pytest.mark.parametrize(
    ("text", "amount", "category", "comment"),
    [
        ("+5000 зарплата", Decimal("5000.00"), "зарплата", None),
        ("-1200 продукты", Decimal("-1200.00"), "продукты", None),
        ("+5000", Decimal("5000.00"), DEFAULT_CATEGORY, None),
        ("- 350,50 такси", Decimal("-350.50"), "такси", None),
        ("-1 200.30 продукты пятёрочка", Decimal("-1200.30"), "продукты", "пятёрочка"),
        ("  +700 Кэшбэк  ", Decimal("700.00"), "кэшбэк", None),
        ("-99 кафе обед с коллегами", Decimal("-99.00"), "кафе", "обед с коллегами"),
    ],
)
def test_parse_operation(text, amount, category, comment):
    operation = parse_operation(text)

    assert operation.amount == amount
    assert operation.category == category
    assert operation.comment == comment


def test_income_flag():
    assert parse_operation("+10 премия").is_income is True
    assert parse_operation("-10 кофе").is_income is False


@pytest.mark.parametrize(
    "text",
    ["", "   ", "привет", "5000 зарплата", "+ зарплата", "-0 продукты", "+0,00 счёт"],
)
def test_parse_operation_errors(text):
    with pytest.raises(ParseError):
        parse_operation(text)


def test_amount_limit():
    with pytest.raises(ParseError):
        parse_operation("+1000000000 наследство")


@pytest.mark.parametrize(
    ("text", "expected"),
    [("+1 еда", True), ("-1", True), ("/start", False), ("баланс", False)],
)
def test_looks_like_operation(text, expected):
    assert looks_like_operation(text) is expected


def test_normalize_category():
    assert normalize_category("  Продукты,  ") == "продукты"
    assert normalize_category("...") == DEFAULT_CATEGORY
    assert len(normalize_category("к" * 100)) == 64
