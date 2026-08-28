"""Запуск REST API: `python -m app.api`."""

import uvicorn

from app.config import settings


def main() -> None:
    """Поднимает uvicorn с настройками из окружения."""
    uvicorn.run(
        "app.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
