import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core import auth
from app.core.config import Settings, get_settings
from app.main import app
from tests.auth_helpers import ISSUER, FakeJwksClient, make_token


@pytest.fixture
def auth_client(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    settings = Settings(  # pyright: ignore[reportCallIssue]
        clerk_jwks_url="https://clerk.example.test/.well-known/jwks.json",
        clerk_issuer=ISSUER,
        clerk_authorized_parties=["http://localhost:3000"],
        cors_origin_regex=r"https://lsym-frontend(-[a-z0-9-]+)?\.vercel\.app",
    )
    app.dependency_overrides[get_settings] = lambda: settings
    monkeypatch.setattr(auth, "get_jwks_client", lambda url: FakeJwksClient())
    yield client


def get_me(client: TestClient, token: str | None) -> tuple[int, dict]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = client.get("/me", headers=headers)
    return response.status_code, response.json()


def test_valid_token_returns_user_id(auth_client: TestClient) -> None:
    assert get_me(auth_client, make_token("user_abc")) == (200, {"user_id": "user_abc"})


def test_vercel_preview_origin_is_an_allowed_party(auth_client: TestClient) -> None:
    token = make_token(azp="https://lsym-frontend-git-feat-x-best57na.vercel.app")
    assert get_me(auth_client, token)[0] == 200


@pytest.mark.parametrize(
    "token",
    [
        None,
        "not-a-jwt",
        make_token(exp=int(time.time()) - 600),
        make_token(iss="https://evil.example.com"),
        make_token(azp="https://evil.example.com"),
    ],
    ids=["missing", "garbage", "expired", "wrong-issuer", "wrong-azp"],
)
def test_bad_tokens_are_rejected(auth_client: TestClient, token: str | None) -> None:
    status, _ = get_me(auth_client, token)
    assert status == 401


def test_auth_not_configured_returns_503(client: TestClient) -> None:
    settings = Settings(clerk_jwks_url=None)  # pyright: ignore[reportCallIssue]
    app.dependency_overrides[get_settings] = lambda: settings
    assert get_me(client, make_token())[0] == 503
