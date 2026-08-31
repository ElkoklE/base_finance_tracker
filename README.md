# Base Finance Tracker

Telegram-бот для ведения персональной финансовой отчётности. Пользователь записывает
доходы и расходы обычными сообщениями (`+5000 зарплата`, `-1200 продукты`), а бот
считает баланс, показывает статистику за месяц и выгружает данные в CSV.
Поверх той же базы работает REST API.

## Возможности

- **Аутентификация** — пользователь определяется по Telegram ID и заводится автоматически.
- **Парсинг операций** — формат `+сумма категория комментарий`, поддержка `,` и `.`,
  разрядов через пробел (`-1 200,50 продукты пятёрочка`).
- **Хранение** — SQLAlchemy 2 (async) + SQLite или PostgreSQL, полный набор CRUD.
- **Отчёты** — текущий баланс, статистика за месяц с разбивкой по категориям.
- **Экспорт** — выгрузка операций в CSV (за месяц или за всё время).
- **REST API** — те же данные через HTTP, документация Swagger из коробки.
- **Продуктовые метрики** — сбор событий и сводка для проверки MVP-гипотезы.

## Стек

Python 3.11+, aiogram 3, SQLAlchemy 2 (asyncio), aiosqlite / asyncpg,
FastAPI + uvicorn, pydantic-settings, pytest.

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env .env               # укажите BOT_TOKEN от @BotFather
python -m app.bot                  # запуск бота
python -m app.api                  # запуск REST API (в отдельном терминале)
```

Таблицы создаются автоматически при первом запуске.

## Переменные окружения

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `BOT_TOKEN` | токен бота от @BotFather | — |
| `DATABASE_URL` | строка подключения к БД | `sqlite+aiosqlite:///./finance.db` |
| `API_HOST` / `API_PORT` | адрес REST API | `127.0.0.1` / `8000` |
| `API_KEY` | значение заголовка `X-API-Key`; пусто — проверка выключена | — |
| `CURRENCY` | валюта в сообщениях | `RUB` |
| `TIMEZONE` | часовой пояс отчётов | `Europe/Moscow` |
| `LOG_LEVEL` | уровень логирования | `INFO` |

Для PostgreSQL достаточно поменять строку подключения:
`DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/finance`.

## Команды бота

| Команда | Что делает |
|---|---|
| `+5000 зарплата` | записывает доход |
| `-1200 продукты пятёрочка` | записывает расход с комментарием |
| `/balance` | текущий баланс и итоги месяца |
| `/stats [ГГГГ-ММ]` | статистика за месяц по категориям |
| `/last [N]` | последние операции |
| `/del ID` | удаление операции |
| `/export [ГГГГ-ММ]` | выгрузка в CSV |
| `/help` | справка |

Первое слово после суммы — категория, остальное — комментарий.

## REST API

Документация: `http://127.0.0.1:8000/docs`. Базовый префикс — `/api/v1`.

| Метод | Путь | Описание |
|---|---|---|
| `GET` | `/health` | проверка доступности |
| `POST` | `/users/{user_id}` | регистрация пользователя |
| `GET` | `/users/{user_id}` | профиль |
| `GET` | `/users/{user_id}/operations` | список операций (`limit`, `offset`, `month`) |
| `POST` | `/users/{user_id}/operations` | создание операции |
| `POST` | `/users/{user_id}/operations/text` | создание операции из текста |
| `GET/PATCH/DELETE` | `/users/{user_id}/operations/{id}` | чтение, изменение, удаление |
| `GET` | `/users/{user_id}/balance` | баланс и суммарные итоги |
| `GET` | `/users/{user_id}/stats?month=2026-08` | статистика за месяц |
| `GET` | `/users/{user_id}/export?month=2026-08` | выгрузка CSV |
| `GET` | `/metrics?days=30` | продуктовые метрики MVP |

## Структура проекта

```
app/
├── api/            REST API: схемы, зависимости, роуты
├── bot/            aiogram: middleware, клавиатуры, хендлеры
├── db/             модели (в т.ч. события), сессия, репозиторий (CRUD)
├── services/       парсер, отчёты, экспорт, метрики, форматирование, даты
├── config.py       настройки из .env
└── logging_setup.py
tests/              pytest: парсер, репозиторий, API
```

Слой хендлеров не работает с БД напрямую: бот и API используют общие
`services/` и `db/repository.py`, поэтому логика не дублируется.

## Тесты

```bash
pytest
```

Покрыты парсер команд, CRUD-слой с агрегатами и все эндпоинты API
(тесты идут на отдельной базе в памяти).

## Полезные команды

```bash
make install   # установка зависимостей
make bot       # запуск бота
make api       # запуск REST API
make metrics   # сводка продуктовых метрик
make test      # тесты
```

Примеры запросов к API — [docs/api_examples.md](docs/api_examples.md).
MVP-гипотеза и определения метрик — [docs/mvp_hypothesis.md](docs/mvp_hypothesis.md).
