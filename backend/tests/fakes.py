"""In-memory stand-ins for the MongoDB repository, used through dependency_overrides."""

from datetime import UTC, datetime
from itertools import count

from app.core.timezone import bangkok_date
from app.db.expenses import DuplicateExpenseError
from app.schemas.expense import CategoryTotal, DailyTotal, Expense, ExpenseCreate, ExpenseUpdate
from app.schemas.slip import SlipExtraction


class FakeExpenseRepository:
    def __init__(self) -> None:
        self.rows: dict[str, tuple[str, Expense]] = {}  # id -> (user_id, expense)
        self._ids = count(1)

    def _owned(self, user_id: str) -> list[Expense]:
        return [e for owner, e in self.rows.values() if owner == user_id]

    async def create(self, user_id: str, data: ExpenseCreate) -> Expense:
        if data.reference and any(e.reference == data.reference for e in self._owned(user_id)):
            raise DuplicateExpenseError
        now = datetime.now(UTC)
        expense = Expense(
            id=f"{next(self._ids):024x}", **data.model_dump(), created_at=now, updated_at=now
        )
        self.rows[expense.id] = (user_id, expense)
        return expense

    async def get(self, user_id: str, expense_id: str) -> Expense | None:
        owner, expense = self.rows.get(expense_id, (None, None))
        return expense if owner == user_id else None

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
        items = [
            e
            for e in self._owned(user_id)
            if start <= e.occurred_at < end and (category is None or e.category == category)
        ]
        items.sort(key=lambda e: e.occurred_at, reverse=True)
        return items[offset : offset + limit], len(items)

    async def update(self, user_id: str, expense_id: str, data: ExpenseUpdate) -> Expense | None:
        expense = await self.get(user_id, expense_id)
        if expense is None:
            return None
        changes = data.model_dump(exclude_unset=True)
        if "category" in changes:
            changes["category_source"] = "user"
        updated = expense.model_copy(update=changes)
        self.rows[expense_id] = (user_id, updated)
        return updated

    async def delete(self, user_id: str, expense_id: str) -> bool:
        if await self.get(user_id, expense_id) is None:
            return False
        del self.rows[expense_id]
        return True

    async def totals_by_category(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[CategoryTotal]:
        items, _ = await self.find_many(user_id, start=start, end=end, limit=10_000)
        totals: dict[str, CategoryTotal] = {}
        for e in items:
            row = totals.setdefault(
                e.category, CategoryTotal(category=e.category, total_satang=0, count=0)
            )
            row.total_satang += e.amount_satang
            row.count += 1
        return sorted(totals.values(), key=lambda r: r.total_satang, reverse=True)

    async def totals_by_day(self, user_id: str, start: datetime, end: datetime) -> list[DailyTotal]:
        items, _ = await self.find_many(user_id, start=start, end=end, limit=10_000)
        days: dict = {}
        for e in items:
            day = bangkok_date(e.occurred_at)
            days[day] = days.get(day, 0) + e.amount_satang
        return [DailyTotal(date=d, total_satang=t) for d, t in sorted(days.items())]

    async def has_reference(self, user_id: str, reference: str) -> bool:
        return any(e.reference == reference for e in self._owned(user_id))

    async def latest_category_for_merchant(self, user_id: str, merchant: str) -> str | None:
        matches = [e for e in self._owned(user_id) if e.merchant == merchant]
        matches.sort(key=lambda e: e.occurred_at, reverse=True)
        return matches[0].category if matches else None


class FakeScanUsageRepository:
    def __init__(self) -> None:
        self.counts: dict[tuple[str, str], int] = {}  # (user_id, month) -> scans

    async def count(self, user_id: str, month: str) -> int:
        return self.counts.get((user_id, month), 0)

    async def try_reserve(self, user_id: str, month: str, limit: int | None) -> bool:
        used = self.counts.get((user_id, month), 0)
        if limit is not None and used >= limit:
            return False
        self.counts[(user_id, month)] = used + 1
        return True

    async def release(self, user_id: str, month: str) -> None:
        used = self.counts.get((user_id, month), 0)
        if used > 0:
            self.counts[(user_id, month)] = used - 1


class FakeExtractor:
    def __init__(self, result: SlipExtraction | Exception) -> None:
        self.result = result
        self.calls = 0

    async def extract(self, image: bytes, media_type: str) -> SlipExtraction:
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return self.result
