"""Runs the real MongoDB queries against a throwaway database.

Skipped when no MongoDB answers at MONGODB_URI (for example in CI without a database).
"""

import asyncio
import os
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

import pytest
from pymongo import AsyncMongoClient

from app.core.timezone import month_range_utc
from app.db.expenses import DuplicateExpenseError, ExpenseRepository, ensure_indexes
from app.schemas.expense import ExpenseCreate, ExpenseUpdate

URI = os.environ["MONGODB_URI"]


def mongo_available() -> bool:
    async def ping() -> bool:
        client: AsyncMongoClient = AsyncMongoClient(URI, serverSelectionTimeoutMS=500)
        try:
            await client.admin.command("ping")
            return True
        except Exception:
            return False
        finally:
            await client.close()

    return asyncio.run(ping())


pytestmark = pytest.mark.skipif(not mongo_available(), reason="MongoDB is not reachable")


def run_with_repo(test: Callable[[ExpenseRepository], Awaitable[None]]) -> None:
    async def runner() -> None:
        client: AsyncMongoClient = AsyncMongoClient(URI, tz_aware=True)
        db = client[f"lsym_test_{uuid.uuid4().hex[:8]}"]
        try:
            await ensure_indexes(db)
            await test(ExpenseRepository(db["expenses"]))
        finally:
            await client.drop_database(db.name)
            await client.close()

    asyncio.run(runner())


def expense(**overrides: object) -> ExpenseCreate:
    data: dict[str, object] = {
        "amount_satang": 10_000,
        "occurred_at": datetime(2026, 12, 10, 5, tzinfo=UTC),
        "category": "food",
        "merchant": "Cafe Amazon",
    }
    data.update(overrides)
    return ExpenseCreate.model_validate(data)


def test_crud_is_scoped_to_the_user() -> None:
    async def scenario(repo: ExpenseRepository) -> None:
        created = await repo.create("alice", expense())
        assert created.occurred_at == datetime(2026, 12, 10, 5, tzinfo=UTC)

        assert await repo.get("bob", created.id) is None
        assert await repo.delete("bob", created.id) is False

        updated = await repo.update("alice", created.id, ExpenseUpdate(category="shopping"))
        assert updated is not None and updated.category_source == "user"

        assert await repo.delete("alice", created.id) is True
        assert await repo.get("alice", created.id) is None

    run_with_repo(scenario)


def test_duplicate_reference_is_rejected_per_user() -> None:
    async def scenario(repo: ExpenseRepository) -> None:
        await repo.create("alice", expense(reference="REF1"))
        with pytest.raises(DuplicateExpenseError):
            await repo.create("alice", expense(reference="REF1"))
        # Another user, or expenses without a reference, never collide.
        await repo.create("bob", expense(reference="REF1"))
        await repo.create("alice", expense())
        await repo.create("alice", expense())

    run_with_repo(scenario)


def test_month_listing_and_summaries_use_bangkok_days() -> None:
    async def scenario(repo: ExpenseRepository) -> None:
        # 18:00 UTC on 10 Dec is 01:00 on 11 Dec in Bangkok.
        await repo.create("alice", expense(occurred_at=datetime(2026, 12, 10, 18, tzinfo=UTC)))
        await repo.create("alice", expense(category="transport", amount_satang=5_000))
        await repo.create("alice", expense(occurred_at=datetime(2026, 11, 2, tzinfo=UTC)))

        start, end = month_range_utc("2026-12")
        items, total = await repo.find_many("alice", start=start, end=end)
        assert total == 2
        assert items[0].occurred_at > items[1].occurred_at

        by_category = await repo.totals_by_category("alice", start, end)
        assert [(c.category, c.total_satang) for c in by_category] == [
            ("food", 10_000),
            ("transport", 5_000),
        ]
        daily = await repo.totals_by_day("alice", start, end)
        assert [(str(d.date), d.total_satang) for d in daily] == [
            ("2026-12-10", 5_000),
            ("2026-12-11", 10_000),
        ]

    run_with_repo(scenario)


def test_latest_category_for_merchant() -> None:
    async def scenario(repo: ExpenseRepository) -> None:
        assert await repo.latest_category_for_merchant("alice", "Cafe Amazon") is None
        await repo.create("alice", expense(occurred_at=datetime(2026, 12, 1, tzinfo=UTC)))
        await repo.create(
            "alice", expense(category="other", occurred_at=datetime(2026, 12, 5, tzinfo=UTC))
        )
        assert await repo.latest_category_for_merchant("alice", "Cafe Amazon") == "other"
        assert await repo.latest_category_for_merchant("bob", "Cafe Amazon") is None

    run_with_repo(scenario)
