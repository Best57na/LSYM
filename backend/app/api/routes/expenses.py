from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.auth import CurrentUserId
from app.core.timezone import current_month, month_range_utc
from app.db.expenses import DuplicateExpenseError, ExpenseRepo
from app.schemas.category import CategoryId
from app.schemas.expense import (
    Expense,
    ExpenseCreate,
    ExpenseList,
    ExpenseSummary,
    ExpenseUpdate,
)

router = APIRouter(prefix="/expenses", tags=["expenses"])

# YYYY-MM with a real month number.
MonthParam = Annotated[
    str | None,
    Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="Bangkok month, e.g. 2026-12"),
]

NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")


@router.get("", response_model=ExpenseList)
async def list_expenses(
    user_id: CurrentUserId,
    repo: ExpenseRepo,
    month: MonthParam = None,
    category: CategoryId | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ExpenseList:
    """The caller's expenses for one month (default: this month), newest first."""
    start, end = month_range_utc(month or current_month())
    items, total = await repo.find_many(
        user_id, start=start, end=end, category=category, limit=limit, offset=offset
    )
    return ExpenseList(items=items, total=total)


@router.get("/summary", response_model=ExpenseSummary)
async def expense_summary(
    user_id: CurrentUserId, repo: ExpenseRepo, month: MonthParam = None
) -> ExpenseSummary:
    """Monthly totals: overall, per category, and per Bangkok day."""
    month = month or current_month()
    start, end = month_range_utc(month)
    by_category = await repo.totals_by_category(user_id, start, end)
    daily = await repo.totals_by_day(user_id, start, end)
    return ExpenseSummary(
        month=month,
        total_satang=sum(c.total_satang for c in by_category),
        count=sum(c.count for c in by_category),
        by_category=by_category,
        daily=daily,
    )


@router.post("", response_model=Expense, status_code=status.HTTP_201_CREATED)
async def create_expense(user_id: CurrentUserId, repo: ExpenseRepo, body: ExpenseCreate) -> Expense:
    try:
        return await repo.create(user_id, body)
    except DuplicateExpenseError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "This slip has already been saved") from exc


@router.get("/{expense_id}", response_model=Expense)
async def get_expense(user_id: CurrentUserId, repo: ExpenseRepo, expense_id: str) -> Expense:
    expense = await repo.get(user_id, expense_id)
    if expense is None:
        raise NOT_FOUND
    return expense


@router.patch("/{expense_id}", response_model=Expense)
async def update_expense(
    user_id: CurrentUserId, repo: ExpenseRepo, expense_id: str, body: ExpenseUpdate
) -> Expense:
    expense = await repo.update(user_id, expense_id, body)
    if expense is None:
        raise NOT_FOUND
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(user_id: CurrentUserId, repo: ExpenseRepo, expense_id: str) -> Response:
    if not await repo.delete(user_id, expense_id):
        raise NOT_FOUND
    return Response(status_code=status.HTTP_204_NO_CONTENT)
