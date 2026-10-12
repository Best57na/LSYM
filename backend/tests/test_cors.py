from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app

PREVIEW_REGEX = r"https://lsym-frontend(-[a-z0-9-]+)?\.vercel\.app"


@pytest.fixture
def preview_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """An app built with CORS_ORIGIN_REGEX set, as on a Vercel deployment."""
    monkeypatch.setenv("CORS_ORIGIN_REGEX", PREVIEW_REGEX)
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        yield client
    get_settings.cache_clear()


def preflight(client: TestClient, origin: str) -> str | None:
    response = client.options(
        "/health", headers={"Origin": origin, "Access-Control-Request-Method": "GET"}
    )
    return response.headers.get("access-control-allow-origin")


@pytest.mark.parametrize(
    "origin",
    [
        "https://lsym-frontend.vercel.app",
        "https://lsym-frontend-git-feat-login-best57na.vercel.app",
    ],
)
def test_vercel_frontend_origins_are_allowed(preview_client: TestClient, origin: str) -> None:
    assert preflight(preview_client, origin) == origin


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example.com",
        "https://lsym-frontend.vercel.app.evil.com",
        "http://lsym-frontend.vercel.app",
    ],
)
def test_other_origins_are_rejected(preview_client: TestClient, origin: str) -> None:
    assert preflight(preview_client, origin) is None
