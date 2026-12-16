"""Runs the real scan-usage queries against a throwaway database.

Skipped when no MongoDB answers at MONGODB_URI (for example in CI without a database).
"""

import asyncio
import uuid
from collections.abc import Awaitable, Callable

import pytest
from pymongo import AsyncMongoClient

from app.db.scan_usage import ScanUsageRepository, ensure_indexes
from tests.test_expense_repository_mongo import URI, mongo_available

pytestmark = pytest.mark.skipif(not mongo_available(), reason="MongoDB is not reachable")

MONTH = "2026-12"


def run_with_repo(test: Callable[[ScanUsageRepository], Awaitable[None]]) -> None:
    async def runner() -> None:
        client: AsyncMongoClient = AsyncMongoClient(URI, tz_aware=True)
        db = client[f"lsym_test_{uuid.uuid4().hex[:8]}"]
        try:
            await ensure_indexes(db)
            await test(ScanUsageRepository(db["scan_usage"]))
        finally:
            await client.drop_database(db.name)
            await client.close()

    asyncio.run(runner())


def test_reserve_stops_at_the_limit() -> None:
    async def scenario(repo: ScanUsageRepository) -> None:
        assert [await repo.try_reserve("alice", MONTH, 2) for _ in range(3)] == [
            True,
            True,
            False,
        ]
        assert await repo.count("alice", MONTH) == 2
        # Other users and other months have their own counters.
        assert await repo.try_reserve("bob", MONTH, 2) is True
        assert await repo.try_reserve("alice", "2027-01", 2) is True

    run_with_repo(scenario)


def test_parallel_reserves_never_exceed_the_limit() -> None:
    async def scenario(repo: ScanUsageRepository) -> None:
        results = await asyncio.gather(*(repo.try_reserve("alice", MONTH, 5) for _ in range(20)))
        assert results.count(True) == 5
        assert await repo.count("alice", MONTH) == 5

    run_with_repo(scenario)


def test_release_gives_a_scan_back_but_never_goes_negative() -> None:
    async def scenario(repo: ScanUsageRepository) -> None:
        await repo.try_reserve("alice", MONTH, 1)
        await repo.release("alice", MONTH)
        await repo.release("alice", MONTH)
        assert await repo.count("alice", MONTH) == 0
        assert await repo.try_reserve("alice", MONTH, 1) is True

    run_with_repo(scenario)


def test_no_limit_always_reserves() -> None:
    async def scenario(repo: ScanUsageRepository) -> None:
        for _ in range(3):
            assert await repo.try_reserve("alice", MONTH, None) is True
        assert await repo.count("alice", MONTH) == 3

    run_with_repo(scenario)
