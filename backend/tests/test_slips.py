from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app
from app.schemas.slip import SlipExtraction
from app.services.slip_extraction import SlipExtractionError, get_slip_extractor
from tests.fakes import FakeExpenseRepository

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 100


class FakeExtractor:
    def __init__(self, result: SlipExtraction | Exception) -> None:
        self.result = result
        self.calls = 0

    async def extract(self, image: bytes, media_type: str) -> SlipExtraction:
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def extraction(**overrides: Any) -> SlipExtraction:
    data: dict[str, Any] = {
        "document_type": "bank_transfer_slip",
        "amount": "125.50",
        "occurred_at": "2026-12-10T12:30",
        "bank": "kbank",
        "merchant": "ร้านส้มตำนัว",
        "reference": "015344123456ABC12345",
        "suggested_category": "food",
    }
    data.update(overrides)
    return SlipExtraction.model_validate(data)


@pytest.fixture
def use_extractor(authed_client: TestClient):
    def install(result: SlipExtraction | Exception) -> FakeExtractor:
        fake = FakeExtractor(result)
        app.dependency_overrides[get_slip_extractor] = lambda: fake
        return fake

    return install


def scan(client: TestClient, data: bytes = JPEG, name: str = "slip.jpg"):
    return client.post("/slips/scan", files={"file": (name, data, "image/jpeg")})


def test_scan_returns_a_suggested_expense(authed_client: TestClient, use_extractor) -> None:
    use_extractor(extraction())
    response = scan(authed_client)
    assert response.status_code == 200
    assert response.json() == {
        "document_type": "bank_transfer_slip",
        "amount_satang": 12_550,
        "occurred_at": "2026-12-10T12:30:00+07:00",
        "bank": "kbank",
        "merchant": "ร้านส้มตำนัว",
        "reference": "015344123456ABC12345",
        "category": "food",
        "category_source": "ai",
        "duplicate": False,
    }


def test_scan_requires_sign_in(client: TestClient) -> None:
    assert scan(client).status_code == 401


def test_scan_strips_account_numbers(authed_client: TestClient, use_extractor) -> None:
    use_extractor(extraction(merchant="นาย สมชาย ใจดี xxx-x-x1234-x"))
    assert scan(authed_client).json()["merchant"] == "นาย สมชาย ใจดี"


def test_history_overrides_ai_category(
    authed_client: TestClient, use_extractor, expense_repo: FakeExpenseRepository
) -> None:
    authed_client.post(
        "/expenses",
        json={
            "amount_satang": 5_000,
            "occurred_at": "2026-12-01T10:00:00+07:00",
            "category": "shopping",
            "merchant": "ร้านส้มตำนัว",
        },
    )
    use_extractor(extraction())
    body = scan(authed_client).json()
    assert (body["category"], body["category_source"]) == ("shopping", "history")


def test_already_saved_slip_is_flagged(authed_client: TestClient, use_extractor) -> None:
    authed_client.post(
        "/expenses",
        json={
            "amount_satang": 12_550,
            "occurred_at": "2026-12-10T12:30:00+07:00",
            "category": "food",
            "reference": "015344123456ABC12345",
            "source": "slip",
        },
    )
    use_extractor(extraction())
    assert scan(authed_client).json()["duplicate"] is True


def test_non_slip_image_is_422(authed_client: TestClient, use_extractor) -> None:
    use_extractor(extraction(document_type="other"))
    assert scan(authed_client).status_code == 422


def test_extraction_failure_is_502(authed_client: TestClient, use_extractor) -> None:
    use_extractor(SlipExtractionError("boom"))
    assert scan(authed_client).status_code == 502


def test_rejects_non_images_before_calling_claude(authed_client: TestClient, use_extractor) -> None:
    fake = use_extractor(extraction())
    assert scan(authed_client, b"%PDF-1.7 ...", "slip.pdf").status_code == 415
    assert scan(authed_client, b"").status_code == 400
    assert fake.calls == 0


def test_rejects_oversized_images(authed_client: TestClient, use_extractor) -> None:
    settings = Settings(slip_max_bytes=50)  # pyright: ignore[reportCallIssue]
    app.dependency_overrides[get_settings] = lambda: settings
    use_extractor(extraction())
    assert scan(authed_client).status_code == 413


def test_scan_without_api_key_is_503(authed_client: TestClient) -> None:
    settings = Settings(anthropic_api_key=None)  # pyright: ignore[reportCallIssue]
    app.dependency_overrides[get_settings] = lambda: settings
    assert scan(authed_client).status_code == 503
