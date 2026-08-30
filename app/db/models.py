"""ORM-модели: пользователь Telegram и его финансовые операции."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utcnow
from app.db.types import Money

INCOME = "income"
EXPENSE = "expense"


class User(Base):
    """Пользователь бота. Идентификатор совпадает с Telegram ID."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[str | None] = mapped_column(String(64), default=None)
    full_name: Mapped[str | None] = mapped_column(String(128), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    operations: Mapped[list["Operation"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    events: Mapped[list["Event"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r}>"


class Operation(Base):
    """Одна операция: доход (сумма > 0) или расход (сумма < 0)."""

    __tablename__ = "operations"
    __table_args__ = (Index("ix_operations_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Money)
    category: Mapped[str] = mapped_column(String(64), default="прочее")
    comment: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

    user: Mapped[User] = relationship(back_populates="operations")

    @property
    def kind(self) -> str:
        """Тип операции: доход или расход."""
        return INCOME if self.amount > 0 else EXPENSE

    @property
    def is_income(self) -> bool:
        return self.amount > 0

    def __repr__(self) -> str:
        return f"<Operation id={self.id} amount={self.amount} category={self.category!r}>"


class Event(Base):
    """Продуктовое событие: что пользователь сделал в боте.

    Нужно для проверки MVP-гипотезы: операции показывают только успешные
    действия, а события — ещё и неудачные попытки ввода и интерес к отчётам.
    """

    __tablename__ = "events"
    __table_args__ = (Index("ix_events_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(64), index=True)
    payload: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)

    user: Mapped[User] = relationship(back_populates="events")

    def __repr__(self) -> str:
        return f"<Event {self.name!r} user={self.user_id}>"
