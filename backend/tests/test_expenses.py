from typing import Any

from fastapi.testclient import TestClient

from tests.fakes import FakeExpenseRepository


def expense_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "amount_satang": 12_550,
        "occurred_at": "2026-12-10T12:30:00+07:00",
        "category": "food",
        "merchant": "Somtam Nua",
        "bank": "kbank",
    }
    body.update(overrides)
    return body


def test_requires_sign_in(client: TestClient) -> None:
    assert client.get("/expenses").status_code == 401


def test_create_then_get(authed_client: TestClient) -> None:
    created = authed_client.post("/expenses", json=expense_body())
    assert created.status_code == 201
    expense = created.json()
    assert expense["amount_satang"] == 12_550
    assert expense["currency"] == "THB"
    assert expense["source"] == "manual"

    fetched = authed_client.get(f"/expenses/{expense['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["merchant"] == "Somtam Nua"


def test_rejects_float_and_negative_amounts(authed_client: TestClient) -> None:
    assert authed_client.post("/expenses", json=expense_body(amount_satang=12.5)).status_code == 422
    assert authed_client.post("/expenses", json=expense_body(amount_satang=-1)).status_code == 422


def test_rejects_dates_without_timezone(authed_client: TestClient) -> None:
    body = expense_body(occurred_at="2026-12-10T12:30:00")
    assert authed_client.post("/expenses", json=body).status_code == 422


def test_duplicate_slip_reference_is_409(authed_client: TestClient) -> None:
    body = expense_body(reference="015344123456ABC", source="slip")
    assert authed_client.post("/expenses", json=body).status_code == 201
    assert authed_client.post("/expenses", json=body).status_code == 409


def test_list_filters_by_bangkok_month(authed_client: TestClient) -> None:
    # 00:30 on 1 Jan in Bangkok is still 31 Dec in UTC: it must count as January.
    authed_client.post("/expenses", json=expense_body(occurred_at="2027-01-01T00:30:00+07:00"))
    authed_client.post("/expenses", json=expense_body(occurred_at="2026-12-31T23:00:00+07:00"))

    dec = authed_client.get("/expenses", params={"month": "2026-12"}).json()
    jan = authed_client.get("/expenses", params={"month": "2027-01"}).json()
    assert dec["total"] == 1
    assert jan["total"] == 1


def test_invalid_month_is_422(authed_client: TestClient) -> None:
    assert authed_client.get("/expenses", params={"month": "2026-13"}).status_code == 422


def test_users_cannot_see_each_others_expenses(
    authed_client: TestClient, expense_repo: FakeExpenseRepository
) -> None:
    other = expense_repo.rows
    created = authed_client.post("/expenses", json=expense_body()).json()
    # Re-own the row as someone else.
    _, expense = other[created["id"]]
    other[created["id"]] = ("user_other", expense)

    assert authed_client.get(f"/expenses/{created['id']}").status_code == 404
    assert authed_client.delete(f"/expenses/{created['id']}").status_code == 404
    assert authed_client.get("/expenses", params={"month": "2026-12"}).json()["total"] == 0


def test_patch_category_marks_it_as_user_choice(authed_client: TestClient) -> None:
    created = authed_client.post(
        "/expenses", json=expense_body(category_source="ai", source="slip")
    ).json()
    updated = authed_client.patch(f"/expenses/{created['id']}", json={"category": "shopping"})
    assert updated.status_code == 200
    assert updated.json()["category"] == "shopping"
    assert updated.json()["category_source"] == "user"


def test_delete(authed_client: TestClient) -> None:
    created = authed_client.post("/expenses", json=expense_body()).json()
    assert authed_client.delete(f"/expenses/{created['id']}").status_code == 204
    assert authed_client.get(f"/expenses/{created['id']}").status_code == 404


def test_unknown_id_is_404(authed_client: TestClient) -> None:
    assert authed_client.get("/expenses/not-an-object-id").status_code == 404


def test_summary(authed_client: TestClient) -> None:
    authed_client.post("/expenses", json=expense_body(amount_satang=10_000))
    authed_client.post("/expenses", json=expense_body(amount_satang=5_000))
    authed_client.post(
        "/expenses",
        json=expense_body(
            amount_satang=20_000, category="transport", occurred_at="2026-12-11T09:00:00+07:00"
        ),
    )

    summary = authed_client.get("/expenses/summary", params={"month": "2026-12"}).json()
    assert summary["total_satang"] == 35_000
    assert summary["count"] == 3
    assert summary["by_category"][0] == {
        "category": "transport",
        "total_satang": 20_000,
        "count": 1,
    }
    assert summary["daily"] == [
        {"date": "2026-12-10", "total_satang": 15_000},
        {"date": "2026-12-11", "total_satang": 20_000},
    ]


def test_categories_are_public(client: TestClient) -> None:
    categories = client.get("/categories").json()
    assert [c["id"] for c in categories][:2] == ["food", "transport"]
