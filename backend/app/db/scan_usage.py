from typing import Annotated

from fastapi import Depends
from pymongo import ASCENDING
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.db.mongo import MongoDocument, get_db

COLLECTION = "scan_usage"


class ScanUsageRepository:
    """Slip scans per user per Bangkok month ('2026-12'). One document each:
    {user_id, month, count}. Every query is scoped to one `user_id`."""

    def __init__(self, collection: AsyncCollection[MongoDocument]) -> None:
        self.collection = collection

    async def count(self, user_id: str, month: str) -> int:
        doc = await self.collection.find_one(
            {"user_id": user_id, "month": month}, projection={"count": 1}
        )
        return int(doc["count"]) if doc else 0

    async def try_reserve(self, user_id: str, month: str, limit: int | None) -> bool:
        """Count one scan if the user is under `limit` (None = no limit). Atomic, so two
        scans sent at once can't both take the last free slot.

        With a limit, the filter only matches a document below it. At the limit the
        upsert tries to insert a second document for the same (user_id, month), which
        the unique index rejects: that DuplicateKeyError means "limit reached".
        """
        query: MongoDocument = {"user_id": user_id, "month": month}
        if limit is not None:
            query["count"] = {"$lt": limit}
        try:
            await self.collection.update_one(query, {"$inc": {"count": 1}}, upsert=True)
        except DuplicateKeyError:
            return False
        return True

    async def release(self, user_id: str, month: str) -> None:
        """Give back a reserved scan (the slip could not be read)."""
        await self.collection.update_one(
            {"user_id": user_id, "month": month, "count": {"$gt": 0}}, {"$inc": {"count": -1}}
        )


async def ensure_indexes(db: AsyncDatabase[MongoDocument]) -> None:
    # Unique: try_reserve relies on it to enforce the monthly limit.
    await db[COLLECTION].create_index(
        [("user_id", ASCENDING), ("month", ASCENDING)], name="user_month_unique", unique=True
    )


def get_scan_usage_repository(
    db: Annotated[AsyncDatabase[MongoDocument], Depends(get_db)],
) -> ScanUsageRepository:
    return ScanUsageRepository(db[COLLECTION])


ScanUsageRepo = Annotated[ScanUsageRepository, Depends(get_scan_usage_repository)]
