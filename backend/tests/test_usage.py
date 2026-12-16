from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core import auth
from app.core.auth import user_plans
from app.core.config import Settings, get_settings
from app.core.timezone import current_month
from app.db.scan_usage import get_scan_usage_repository
from app.main import app
from app.services.slip_extraction import SlipExtractionError
from tests.auth_helpers import ISSUER, FakeJwksClient, make_token
from tests.fakes import FakeScanUsageRepository
from tests.test_slips import extraction, scan

LIMIT = 30


@pytest.mark.parametrize(
    ("claim", "expected"),
    [
        ("u:pro", {"pro"}),
        ("u:free_user", {"free_user"}),
        ("o:team, u:pro", {"pro"}),  # org plans are not the user's plan
        ("uo:pro", {"pro"}),
        ("garbage,u:", set()),
        (None, set()),
        (123, set()),
    ],
)
def test_user_plans_reads_the_user_scope(claim: object, expected: set[str]) -> None:
    assert user_plans({"pla": claim}) == expected


# --- plan from a real (test-signed) token -----------------------------------------


@pytest.fixture
def token_client(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    settings = Settings(  # pyright: ignore[reportCallIssue]
        clerk_jwks_url="https://clerk.example.test/.well-known/jwks.json",
        clerk_issuer=ISSUER,
        clerk_authorized_parties=["http://localhost:3000"],
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_scan_usage_repository] = FakeScanUsageRepository
    monkeypatch.setattr(auth, "get_jwks_client", lambda url: FakeJwksClient())
    yield client


@pytest.mark.parametrize(
    ("claims", "plan", "limit"),
    [({"pla": "u:pro"}, "pro", None), ({"pla": "u:free_user"}, "free", LIMIT), ({}, "free", LIMIT)],
    ids=["pro", "free-plan", "no-billing-claim"],
)
def test_usage_reports_plan_from_token(
    token_client: TestClient, claims: dict, plan: str, limit: int | None
) -> None:
    token = make_token("user_abc", **claims)
    response = token_client.get("/usage", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {
        "plan": plan,
        "month": current_month(),
        "scans_used": 0,
        "scans_limit": limit,
    }


def test_usage_requires_sign_in(client: TestClient) -> None:
    assert client.get("/usage").status_code == 401


# --- monthly scan limit -----------------------------------------------------------


def fill_quota(scan_usage: FakeScanUsageRepository, user_id: str, used: int = LIMIT) -> None:
    scan_usage.counts[(user_id, current_month())] = used


def test_scan_counts_towards_usage(
    authed_client: TestClient, use_extractor, scan_usage: FakeScanUsageRepository, user_id: str
) -> None:
    use_extractor(extraction())
    assert scan(authed_client).status_code == 200
    assert authed_client.get("/usage").json()["scans_used"] == 1


def test_free_plan_blocks_scans_over_the_limit(
    authed_client: TestClient, use_extractor, scan_usage: FakeScanUsageRepository, user_id: str
) -> None:
    fake = use_extractor(extraction())
    fill_quota(scan_usage, user_id)
    response = scan(authed_client)
    assert response.status_code == 402
    assert "Upgrade to Pro" in response.json()["detail"]
    assert fake.calls == 0  # Claude is not called


def test_last_free_scan_is_allowed(
    authed_client: TestClient, use_extractor, scan_usage: FakeScanUsageRepository, user_id: str
) -> None:
    use_extractor(extraction())
    fill_quota(scan_usage, user_id, LIMIT - 1)
    assert scan(authed_client).status_code == 200
    assert scan(authed_client).status_code == 402


@pytest.mark.parametrize("plan", ["pro"])
def test_pro_plan_has_no_limit(
    authed_client: TestClient, use_extractor, scan_usage: FakeScanUsageRepository, user_id: str
) -> None:
    use_extractor(extraction())
    fill_quota(scan_usage, user_id, 500)
    assert scan(authed_client).status_code == 200
    usage = authed_client.get("/usage").json()
    assert usage == {
        "plan": "pro",
        "month": current_month(),
        "scans_used": 501,
        "scans_limit": None,
    }


@pytest.mark.parametrize(
    "result",
    [SlipExtractionError("boom"), extraction(document_type="other")],
    ids=["claude-error", "not-a-slip"],
)
def test_failed_scans_are_refunded(
    authed_client: TestClient, use_extractor, scan_usage: FakeScanUsageRepository, result
) -> None:
    use_extractor(result)
    assert scan(authed_client).status_code in (422, 502)
    assert authed_client.get("/usage").json()["scans_used"] == 0


def test_invalid_upload_does_not_use_a_scan(
    authed_client: TestClient, use_extractor, scan_usage: FakeScanUsageRepository
) -> None:
    use_extractor(extraction())
    assert scan(authed_client, data=b"not an image").status_code == 415
    assert authed_client.get("/usage").json()["scans_used"] == 0
