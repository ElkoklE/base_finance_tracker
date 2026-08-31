"""Эндпоинты REST API."""

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import SessionDep
from app.api.schemas import (
    BalanceRead,
    MetricsRead,
    MonthStatsRead,
    OperationCreate,
    OperationList,
    OperationRead,
    OperationText,
    OperationUpdate,
    UserRead,
)
from app.db import repository
from app.services.dates import month_bounds, parse_month
from app.services.export import build_filename, export_operations
from app.services.metrics import DEFAULT_PERIOD_DAYS, build_metrics
from app.services.parser import ParseError, normalize_category, parse_operation
from app.services.reports import build_month_report

UNPROCESSABLE = 422

router = APIRouter(prefix="/api/v1")

users_router = APIRouter(prefix="/users", tags=["users"])
operations_router = APIRouter(prefix="/users/{user_id}/operations", tags=["operations"])
reports_router = APIRouter(prefix="/users/{user_id}", tags=["reports"])
metrics_router = APIRouter(prefix="/metrics", tags=["metrics"])


def _parse_month_or_422(month: str | None) -> tuple[int, int] | None:
    """Разбирает параметр month, отдавая 422 при ошибке."""
    if month is None:
        return None
    try:
        return parse_month(month)
    except ValueError as error:
        raise HTTPException(status_code=UNPROCESSABLE, detail=str(error)) from error


async def _require_user(session: SessionDep, user_id: int) -> None:
    """Проверяет, что пользователь зарегистрирован."""
    if await repository.get_user(session, user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )


@users_router.post("/{user_id}", response_model=UserRead, summary="Регистрация пользователя")
async def register_user(
    session: SessionDep,
    user_id: int,
    username: str | None = None,
    full_name: str | None = None,
) -> UserRead:
    """Создаёт пользователя по Telegram ID или обновляет профиль."""
    user = await repository.get_or_create_user(session, user_id, username, full_name)
    return UserRead.model_validate(user)


@users_router.get("/{user_id}", response_model=UserRead, summary="Профиль пользователя")
async def read_user(session: SessionDep, user_id: int) -> UserRead:
    """Возвращает пользователя по Telegram ID."""
    user = await repository.get_user(session, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден"
        )
    return UserRead.model_validate(user)


@operations_router.get("", response_model=OperationList, summary="Список операций")
async def read_operations(
    session: SessionDep,
    user_id: int,
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    month: str | None = Query(default=None, examples=["2026-08"]),
) -> OperationList:
    """Отдаёт операции пользователя с пагинацией и фильтром по месяцу."""
    await _require_user(session, user_id)
    period = _parse_month_or_422(month)
    start, end = month_bounds(*period) if period else (None, None)

    items = await repository.list_operations(
        session, user_id=user_id, limit=limit, offset=offset, start=start, end=end
    )
    total = await repository.count_operations(session, user_id, start=start, end=end)
    return OperationList(
        total=total, items=[OperationRead.model_validate(item) for item in items]
    )


@operations_router.post(
    "", response_model=OperationRead, status_code=status.HTTP_201_CREATED,
    summary="Создать операцию",
)
async def create_operation(
    session: SessionDep, user_id: int, payload: OperationCreate
) -> OperationRead:
    """Создаёт операцию; пользователь регистрируется автоматически."""
    await repository.get_or_create_user(session, user_id)
    operation = await repository.add_operation(
        session,
        user_id=user_id,
        amount=payload.amount,
        category=normalize_category(payload.category),
        comment=payload.comment,
    )
    return OperationRead.model_validate(operation)


@operations_router.post(
    "/text", response_model=OperationRead, status_code=status.HTTP_201_CREATED,
    summary="Создать операцию из текста",
)
async def create_operation_from_text(
    session: SessionDep, user_id: int, payload: OperationText
) -> OperationRead:
    """Принимает строку вида `+5000 зарплата` — тот же парсер, что и в боте."""
    try:
        parsed = parse_operation(payload.text)
    except ParseError as error:
        raise HTTPException(status_code=UNPROCESSABLE, detail=str(error)) from error

    await repository.get_or_create_user(session, user_id)
    operation = await repository.add_operation(
        session,
        user_id=user_id,
        amount=parsed.amount,
        category=parsed.category,
        comment=parsed.comment,
    )
    return OperationRead.model_validate(operation)


@operations_router.get(
    "/{operation_id}", response_model=OperationRead, summary="Одна операция"
)
async def read_operation(
    session: SessionDep, user_id: int, operation_id: int
) -> OperationRead:
    """Возвращает операцию пользователя по идентификатору."""
    operation = await repository.get_operation(session, operation_id, user_id)
    if operation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Операция не найдена"
        )
    return OperationRead.model_validate(operation)


@operations_router.patch(
    "/{operation_id}", response_model=OperationRead, summary="Изменить операцию"
)
async def update_operation(
    session: SessionDep, user_id: int, operation_id: int, payload: OperationUpdate
) -> OperationRead:
    """Меняет сумму, категорию или комментарий операции."""
    category = normalize_category(payload.category) if payload.category else None
    operation = await repository.update_operation(
        session,
        operation_id=operation_id,
        user_id=user_id,
        amount=payload.amount,
        category=category,
        comment=payload.comment,
    )
    if operation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Операция не найдена"
        )
    return OperationRead.model_validate(operation)


@operations_router.delete(
    "/{operation_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить операцию"
)
async def delete_operation(session: SessionDep, user_id: int, operation_id: int) -> Response:
    """Удаляет операцию пользователя."""
    if not await repository.delete_operation(session, operation_id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Операция не найдена"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@reports_router.get("/balance", response_model=BalanceRead, summary="Баланс")
async def read_balance(session: SessionDep, user_id: int) -> BalanceRead:
    """Текущий баланс и суммарные доходы/расходы."""
    await _require_user(session, user_id)
    totals = await repository.get_totals(session, user_id)
    return BalanceRead(
        user_id=user_id,
        balance=await repository.get_balance(session, user_id),
        income=totals.income,
        expense=totals.expense,
        operations=await repository.count_operations(session, user_id),
    )


@reports_router.get("/stats", response_model=MonthStatsRead, summary="Статистика за месяц")
async def read_stats(
    session: SessionDep, user_id: int, month: str | None = Query(default=None)
) -> MonthStatsRead:
    """Доходы, расходы и разбивка по категориям за месяц."""
    await _require_user(session, user_id)
    year, month_number = _parse_month_or_422(month) or parse_month(None)
    report = await build_month_report(session, user_id, year, month_number)

    return MonthStatsRead(
        year=report.year,
        month=report.month,
        income=report.income,
        expense=report.expense,
        saldo=report.saldo,
        operations=report.operations,
        expenses_by_category=[item._asdict() for item in report.top_expenses],
        incomes_by_category=[item._asdict() for item in report.top_incomes],
    )


@reports_router.get("/export", summary="Выгрузка в CSV", response_class=Response)
async def export_csv(
    session: SessionDep, user_id: int, month: str | None = Query(default=None)
) -> Response:
    """Отдаёт операции в формате CSV."""
    await _require_user(session, user_id)
    period = _parse_month_or_422(month)
    year, month_number = period if period else (None, None)

    content, _ = await export_operations(session, user_id, year=year, month=month_number)
    filename = build_filename(year, month_number)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@metrics_router.get("", response_model=MetricsRead, summary="Продуктовые метрики")
async def read_metrics(
    session: SessionDep,
    days: int = Query(default=DEFAULT_PERIOD_DAYS, ge=1, le=365),
) -> MetricsRead:
    """Метрики по всем пользователям для проверки MVP-гипотезы."""
    report = await build_metrics(session, days=days)
    return MetricsRead.model_validate(report)


router.include_router(metrics_router)
router.include_router(users_router)
router.include_router(operations_router)
router.include_router(reports_router)
