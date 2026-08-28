"""Тесты REST API."""

from decimal import Decimal

from app.services.dates import now_local
from tests.conftest import USER_ID

BASE = f"/api/v1/users/{USER_ID}"
CURRENT_MONTH = now_local().strftime("%Y-%m")


async def _create(client, text: str) -> dict:
    """Создаёт операцию из текста и возвращает тело ответа."""
    response = await client.post(f"{BASE}/operations/text", json={"text": text})
    assert response.status_code == 201, response.text
    return response.json()


async def test_health(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_create_operation(client):
    response = await client.post(
        f"{BASE}/operations",
        json={"amount": "-1200.50", "category": "Продукты", "comment": "пятёрочка"},
    )

    assert response.status_code == 201
    body = response.json()
    assert Decimal(str(body["amount"])) == Decimal("-1200.50")
    assert body["category"] == "продукты"
    assert body["kind"] == "expense"
    assert body["user_id"] == USER_ID


async def test_create_operation_from_text(client):
    body = await _create(client, "+5000 зарплата аванс")

    assert Decimal(str(body["amount"])) == Decimal("5000.00")
    assert body["category"] == "зарплата"
    assert body["comment"] == "аванс"
    assert body["kind"] == "income"


async def test_create_operation_invalid_text(client):
    response = await client.post(f"{BASE}/operations/text", json={"text": "привет"})

    assert response.status_code == 422


async def test_zero_amount_rejected(client):
    response = await client.post(f"{BASE}/operations", json={"amount": "0", "category": "тест"})

    assert response.status_code == 422


async def test_list_operations(client):
    await _create(client, "+5000 зарплата")
    await _create(client, "-1200 продукты")

    response = await client.get(f"{BASE}/operations", params={"limit": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 1


async def test_list_operations_month_filter(client):
    await _create(client, "-700 такси")

    current = await client.get(f"{BASE}/operations", params={"month": CURRENT_MONTH})
    empty = await client.get(f"{BASE}/operations", params={"month": "1999-01"})

    assert current.json()["total"] == 1
    assert empty.json()["total"] == 0


async def test_update_and_delete_operation(client):
    operation = await _create(client, "-100 кофе")
    operation_id = operation["id"]

    patched = await client.patch(
        f"{BASE}/operations/{operation_id}", json={"category": "Кафе"}
    )
    assert patched.status_code == 200
    assert patched.json()["category"] == "кафе"

    deleted = await client.delete(f"{BASE}/operations/{operation_id}")
    assert deleted.status_code == 204

    missing = await client.get(f"{BASE}/operations/{operation_id}")
    assert missing.status_code == 404


async def test_balance(client):
    await _create(client, "+5000 зарплата")
    await _create(client, "-1200,50 продукты")

    response = await client.get(f"{BASE}/balance")

    assert response.status_code == 200
    body = response.json()
    assert Decimal(str(body["balance"])) == Decimal("3799.50")
    assert Decimal(str(body["income"])) == Decimal("5000.00")
    assert Decimal(str(body["expense"])) == Decimal("1200.50")
    assert body["operations"] == 2


async def test_month_stats(client):
    await _create(client, "+5000 зарплата")
    await _create(client, "-2000 аренда")

    response = await client.get(f"{BASE}/stats", params={"month": CURRENT_MONTH})

    assert response.status_code == 200
    body = response.json()
    assert Decimal(str(body["saldo"])) == Decimal("3000.00")
    assert body["expenses_by_category"][0]["category"] == "аренда"
    assert body["incomes_by_category"][0]["count"] == 1


async def test_stats_invalid_month(client):
    await _create(client, "+1 тест")

    response = await client.get(f"{BASE}/stats", params={"month": "август"})

    assert response.status_code == 422


async def test_export_csv(client):
    await _create(client, "-1200,50 продукты пятёрочка")

    response = await client.get(f"{BASE}/export")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "finance_all.csv" in response.headers["content-disposition"]

    text = response.content.decode("utf-8-sig")
    assert text.splitlines()[0].startswith("id;дата;тип")
    assert "продукты;пятёрочка" in text


async def test_unknown_user(client):
    response = await client.get(f"{BASE}/balance")

    assert response.status_code == 404
