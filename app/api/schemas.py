"""Схемы запросов и ответов REST API."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.parser import CATEGORY_MAX_LEN, COMMENT_MAX_LEN, DEFAULT_CATEGORY


class UserRead(BaseModel):
    """Пользователь бота."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str | None = None
    full_name: str | None = None
    created_at: datetime


class OperationCreate(BaseModel):
    """Создание операции: сумма со знаком, категория, комментарий."""

    amount: Decimal = Field(description="Положительная сумма — доход, отрицательная — расход")
    category: str = Field(default=DEFAULT_CATEGORY, max_length=CATEGORY_MAX_LEN)
    comment: str | None = Field(default=None, max_length=COMMENT_MAX_LEN)

    @field_validator("amount")
    @classmethod
    def check_amount(cls, value: Decimal) -> Decimal:
        if value == 0:
            raise ValueError("Сумма не может быть нулевой")
        return value


class OperationUpdate(BaseModel):
    """Частичное обновление операции."""

    amount: Decimal | None = None
    category: str | None = Field(default=None, max_length=CATEGORY_MAX_LEN)
    comment: str | None = Field(default=None, max_length=COMMENT_MAX_LEN)


class OperationText(BaseModel):
    """Создание операции из текста, как в чате бота."""

    text: str = Field(examples=["+5000 зарплата", "-1200 продукты"])


class OperationRead(BaseModel):
    """Операция в ответе API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: Decimal
    category: str
    comment: str | None
    kind: str
    created_at: datetime


class OperationList(BaseModel):
    """Постраничный список операций."""

    total: int
    items: list[OperationRead]


class BalanceRead(BaseModel):
    """Сводка по балансу."""

    user_id: int
    balance: Decimal
    income: Decimal
    expense: Decimal
    operations: int


class CategoryRead(BaseModel):
    """Итог по категории."""

    category: str
    total: Decimal
    count: int


class MonthStatsRead(BaseModel):
    """Статистика за месяц."""

    year: int
    month: int
    income: Decimal
    expense: Decimal
    saldo: Decimal
    operations: int
    expenses_by_category: list[CategoryRead]
    incomes_by_category: list[CategoryRead]
