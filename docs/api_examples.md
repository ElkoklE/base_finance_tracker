# Примеры запросов к API

Базовый адрес — `http://127.0.0.1:8000/api/v1`, `USER_ID` — Telegram ID пользователя.
Если в `.env` задан `API_KEY`, к каждому запросу добавляется заголовок
`-H "X-API-Key: $API_KEY"`.

## Регистрация пользователя

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/users/123456789?username=tester"
```

## Добавление операций

```bash
# структурированный запрос
curl -X POST http://127.0.0.1:8000/api/v1/users/123456789/operations \
  -H "Content-Type: application/json" \
  -d '{"amount": "-1200.50", "category": "продукты", "comment": "пятёрочка"}'

# то же самое строкой, как в чате бота
curl -X POST http://127.0.0.1:8000/api/v1/users/123456789/operations/text \
  -H "Content-Type: application/json" \
  -d '{"text": "+5000 зарплата аванс"}'
```

Ответ:

```json
{
  "id": 1,
  "user_id": 123456789,
  "amount": "5000.00",
  "category": "зарплата",
  "comment": "аванс",
  "kind": "income",
  "created_at": "2026-08-30T09:12:44"
}
```

## Список, изменение и удаление

```bash
curl "http://127.0.0.1:8000/api/v1/users/123456789/operations?limit=20&month=2026-08"

curl -X PATCH http://127.0.0.1:8000/api/v1/users/123456789/operations/1 \
  -H "Content-Type: application/json" \
  -d '{"category": "кафе"}'

curl -X DELETE http://127.0.0.1:8000/api/v1/users/123456789/operations/1
```

## Отчёты и выгрузка

```bash
curl http://127.0.0.1:8000/api/v1/users/123456789/balance

curl "http://127.0.0.1:8000/api/v1/users/123456789/stats?month=2026-08"

curl -o finance.csv \
  "http://127.0.0.1:8000/api/v1/users/123456789/export?month=2026-08"
```

Статистика возвращает итоги месяца и топ категорий:

```json
{
  "year": 2026,
  "month": 8,
  "income": "50000.00",
  "expense": "12450.30",
  "saldo": "37549.70",
  "operations": 24,
  "expenses_by_category": [{"category": "продукты", "total": "8200.00", "count": 12}],
  "incomes_by_category": [{"category": "зарплата", "total": "50000.00", "count": 1}]
}
```

## Коды ответов

| Код | Когда |
|---|---|
| `201` | операция создана |
| `204` | операция удалена |
| `401` | неверный или отсутствующий `X-API-Key` |
| `404` | пользователь или операция не найдены |
| `422` | не удалось разобрать текст операции, месяц или сумму |
