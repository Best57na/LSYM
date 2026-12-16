from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from app.schemas.bank import BankCode
from app.schemas.category import CategoryId

# 1,000,000,000 baht. Anything larger is a typo or a misread slip.
MAX_AMOUNT_SATANG = 100_000_000_000

type ExpenseSource = Literal["slip", "manual"]
# Who picked the category: the AI, the user's own history with this merchant, or the user.
type CategorySource = Literal["ai", "history", "user"]


class ExpenseBase(BaseModel):
    amount_satang: int = Field(
        gt=0, le=MAX_AMOUNT_SATANG, description="Amount in satang (1/100 baht)"
    )
    occurred_at: AwareDatetime = Field(description="When the payment happened, with a UTC offset")
    category: CategoryId
    merchant: str | None = Field(default=None, max_length=120, description="Recipient or store")
    bank: BankCode | None = None
    note: str | None = Field(default=None, max_length=500)


class ExpenseCreate(ExpenseBase):
    source: ExpenseSource = "manual"
    category_source: CategorySource = "user"
    # Transaction reference printed on the slip. Used only to catch duplicate uploads.
    reference: str | None = Field(default=None, max_length=64)


class ExpenseUpdate(BaseModel):
    """PATCH body: only the fields that are sent change."""

    amount_satang: int | None = Field(default=None, gt=0, le=MAX_AMOUNT_SATANG)
    occurred_at: AwareDatetime | None = None
    category: CategoryId | None = None
    merchant: str | None = Field(default=None, max_length=120)
    bank: BankCode | None = None
    note: str | None = Field(default=None, max_length=500)


class Expense(ExpenseBase):
    id: str
    currency: Literal["THB"] = "THB"
    source: ExpenseSource
    category_source: CategorySource
    reference: str | None = None
    created_at: datetime
    updated_at: datetime


class ExpenseList(BaseModel):
    items: list[Expense]
    total: int


class CategoryTotal(BaseModel):
    category: CategoryId
    total_satang: int
    count: int


class DailyTotal(BaseModel):
    date: date  # Bangkok calendar day
    total_satang: int


class ExpenseSummary(BaseModel):
    month: str
    total_satang: int
    count: int
    by_category: list[CategoryTotal]
    daily: list[DailyTotal]
