from datetime import UTC, datetime
from typing import Annotated

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends
from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.timezone import BANGKOK_TZ_NAME
from app.db.mongo import MongoDocument, get_db
from app.schemas.expense import (
    CategoryTotal,
    DailyTotal,
    Expense,
    ExpenseCreate,
    ExpenseUpdate,
)

COLLECTION = "expenses"


class DuplicateExpenseError(Exception):
    """An expense with the same slip reference already exists for this user."""


def _to_object_id(expense_id: str) -> ObjectId | None:
    try:
        return ObjectId(expense_id)
    except (InvalidId, TypeError):
        return None


def _to_expense(doc: MongoDocument) -> Expense:
    return Expense(id=str(doc["_id"]), **{k: v for k, v in doc.items() if k != "_id"})


class ExpenseRepository:
    """All MongoDB access for expenses. Every query is scoped to one `user_id`."""

    def __init__(self, collection: AsyncCollection[MongoDocument]) -> None:
        self.collection = collection

    async def create(self, user_id: str, data: ExpenseCreate) -> Expense:
        now = datetime.now(UTC)
        doc: MongoDocument = {
            "user_id": user_id,
            **data.model_dump(),
            "currency": "THB",
            "created_at": now,
            "updated_at": now,
        }
        try:
            result = await self.collection.insert_one(doc)
        except DuplicateKeyError as exc:
            raise DuplicateExpenseError from exc
        doc["_id"] = result.inserted_id
        return _to_expense(doc)

    async def get(self, user_id: str, expense_id: str) -> Expense | None:
        oid = _to_object_id(expense_id)
        if oid is None:
            return None
        doc = await self.collection.find_one({"_id": oid, "user_id": user_id})
        return _to_expense(doc) if doc else None

    async def find_many(
        self,
        user_id: str,
        *,
        start: datetime,
        end: datetime,
        category: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Expense], int]:
        query: MongoDocument = {"user_id": user_id, "occurred_at": {"$gte": start, "$lt": end}}
        if category:
            query["category"] = category
        total = await self.collection.count_documents(query)
        cursor = (
            self.collection.find(query)
            .sort([("occurred_at", DESCENDING), ("_id", DESCENDING)])
            .skip(offset)
            .limit(limit)
        )
        return [_to_expense(doc) async for doc in cursor], total

    async def update(self, user_id: str, expense_id: str, data: ExpenseUpdate) -> Expense | None:
        oid = _to_object_id(expense_id)
        if oid is None:
            return None
        changes = data.model_dump(exclude_unset=True)
        # Picking a category by hand makes it the user's choice from now on.
        if "category" in changes:
            changes["category_source"] = "user"
        changes["updated_at"] = datetime.now(UTC)
        doc = await self.collection.find_one_and_update(
            {"_id": oid, "user_id": user_id},
            {"$set": changes},
            return_document=ReturnDocument.AFTER,
        )
        return _to_expense(doc) if doc else None

    async def delete(self, user_id: str, expense_id: str) -> bool:
        oid = _to_object_id(expense_id)
        if oid is None:
            return False
        result = await self.collection.delete_one({"_id": oid, "user_id": user_id})
        return result.deleted_count == 1

    async def totals_by_category(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[CategoryTotal]:
        pipeline: list[MongoDocument] = [
            {"$match": {"user_id": user_id, "occurred_at": {"$gte": start, "$lt": end}}},
            {
                "$group": {
                    "_id": "$category",
                    "total_satang": {"$sum": "$amount_satang"},
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"total_satang": -1}},
        ]
        cursor = await self.collection.aggregate(pipeline)
        return [
            CategoryTotal(category=row["_id"], total_satang=row["total_satang"], count=row["count"])
            async for row in cursor
        ]

    async def totals_by_day(self, user_id: str, start: datetime, end: datetime) -> list[DailyTotal]:
        pipeline: list[MongoDocument] = [
            {"$match": {"user_id": user_id, "occurred_at": {"$gte": start, "$lt": end}}},
            {
                "$group": {
                    # Group by the Bangkok calendar day, not the UTC one.
                    "_id": {
                        "$dateToString": {
                            "format": "%Y-%m-%d",
                            "date": "$occurred_at",
                            "timezone": BANGKOK_TZ_NAME,
                        }
                    },
                    "total_satang": {"$sum": "$amount_satang"},
                }
            },
            {"$sort": {"_id": 1}},
        ]
        cursor = await self.collection.aggregate(pipeline)
        return [
            DailyTotal(date=row["_id"], total_satang=row["total_satang"]) async for row in cursor
        ]

    async def has_reference(self, user_id: str, reference: str) -> bool:
        return (
            await self.collection.count_documents(
                {"user_id": user_id, "reference": reference}, limit=1
            )
            > 0
        )

    async def latest_category_for_merchant(self, user_id: str, merchant: str) -> str | None:
        """The category this user last chose (or kept) for this merchant, if any."""
        doc = await self.collection.find_one(
            {"user_id": user_id, "merchant": merchant},
            projection={"category": 1},
            sort=[("occurred_at", DESCENDING)],
        )
        return doc["category"] if doc else None


async def ensure_indexes(db: AsyncDatabase[MongoDocument]) -> None:
    """Create the indexes the queries above rely on. Safe to run on every startup."""
    collection = db[COLLECTION]
    await collection.create_index(
        [("user_id", ASCENDING), ("occurred_at", DESCENDING)], name="user_occurred_at"
    )
    await collection.create_index(
        [("user_id", ASCENDING), ("merchant", ASCENDING), ("occurred_at", DESCENDING)],
        name="user_merchant",
    )
    # One expense per slip: the same transaction reference can't be saved twice.
    # Partial, so manual expenses without a reference don't collide with each other.
    await collection.create_index(
        [("user_id", ASCENDING), ("reference", ASCENDING)],
        name="user_reference_unique",
        unique=True,
        partialFilterExpression={"reference": {"$type": "string"}},
    )


def get_expense_repository(
    db: Annotated[AsyncDatabase[MongoDocument], Depends(get_db)],
) -> ExpenseRepository:
    return ExpenseRepository(db[COLLECTION])


ExpenseRepo = Annotated[ExpenseRepository, Depends(get_expense_repository)]
