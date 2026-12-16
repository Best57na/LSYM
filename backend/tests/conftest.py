import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

# Tests must not depend on a developer's .env or a live database.
# Set before importing the app, because settings are read at import time.
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")

from app.core.auth import CurrentUser, Plan, get_current_user, get_current_user_id  # noqa: E402
from app.db.expenses import get_expense_repository  # noqa: E402
from app.db.scan_usage import get_scan_usage_repository  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas.slip import SlipExtraction  # noqa: E402
from app.services.slip_extraction import get_slip_extractor  # noqa: E402
from tests.fakes import (  # noqa: E402
    FakeExpenseRepository,
    FakeExtractor,
    FakeScanUsageRepository,
)


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A test client with the app's startup/shutdown (lifespan) running.
    Dependency overrides set in a test are cleared afterwards."""
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def user_id() -> str:
    return "user_test"


@pytest.fixture
def expense_repo() -> FakeExpenseRepository:
    return FakeExpenseRepository()


@pytest.fixture
def plan() -> Plan:
    """The signed-in test user's billing plan. Override in a test module or parametrize."""
    return "free"


@pytest.fixture
def scan_usage() -> FakeScanUsageRepository:
    return FakeScanUsageRepository()


@pytest.fixture
def authed_client(
    client: TestClient,
    user_id: str,
    plan: Plan,
    expense_repo: FakeExpenseRepository,
    scan_usage: FakeScanUsageRepository,
) -> TestClient:
    """A client whose requests are signed in as `user_id` on `plan`, backed by in-memory repos."""
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(id=user_id, plan=plan)
    app.dependency_overrides[get_current_user_id] = lambda: user_id
    app.dependency_overrides[get_expense_repository] = lambda: expense_repo
    app.dependency_overrides[get_scan_usage_repository] = lambda: scan_usage
    return client


@pytest.fixture
def use_extractor(authed_client: TestClient):
    """Install a fake Claude extractor that returns (or raises) `result`."""

    def install(result: SlipExtraction | Exception) -> FakeExtractor:
        fake = FakeExtractor(result)
        app.dependency_overrides[get_slip_extractor] = lambda: fake
        return fake

    return install
