import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

# Tests must not depend on a developer's .env or a live database.
# Set before importing the app, because settings are read at import time.
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")

from app.core.auth import get_current_user_id  # noqa: E402
from app.db.expenses import get_expense_repository  # noqa: E402
from app.main import app  # noqa: E402
from tests.fakes import FakeExpenseRepository  # noqa: E402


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
def authed_client(
    client: TestClient, user_id: str, expense_repo: FakeExpenseRepository
) -> TestClient:
    """A client whose requests are signed in as `user_id`, backed by an in-memory repo."""
    app.dependency_overrides[get_current_user_id] = lambda: user_id
    app.dependency_overrides[get_expense_repository] = lambda: expense_repo
    return client
