"""REST API поверх той же базы, что использует бот."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.api.deps import verify_api_key
from app.api.routes import router
from app.db.session import dispose_db, init_db
from app.logging_setup import setup_logging

DESCRIPTION = (
    "Программный доступ к данным финансового трекера: операции, баланс, "
    "статистика за месяц и выгрузка в CSV."
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Готовит базу при старте и закрывает соединения при остановке."""
    setup_logging()
    await init_db()
    yield
    await dispose_db()


def create_app() -> FastAPI:
    """Собирает приложение FastAPI."""
    app = FastAPI(
        title="Finance Tracker API",
        description=DESCRIPTION,
        version="1.0.0",
        lifespan=lifespan,
        dependencies=[Depends(verify_api_key)],
    )

    app.include_router(router)

    @app.get("/health", tags=["service"], summary="Проверка доступности")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
