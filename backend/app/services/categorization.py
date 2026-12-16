"""Pick a category for a scanned slip.

The user's own history wins over the AI: if they already saved an expense for the same
merchant, reuse the category they chose then. Otherwise use Claude's suggestion.
"""

from typing import Protocol

from app.schemas.category import CATEGORY_IDS, CategoryId
from app.schemas.expense import CategorySource


class MerchantHistory(Protocol):
    async def latest_category_for_merchant(self, user_id: str, merchant: str) -> str | None: ...


async def choose_category(
    history: MerchantHistory,
    user_id: str,
    merchant: str | None,
    ai_suggestion: CategoryId,
) -> tuple[CategoryId, CategorySource]:
    if merchant:
        previous = await history.latest_category_for_merchant(user_id, merchant)
        if previous in CATEGORY_IDS:
            return previous, "history"  # pyright: ignore[reportReturnType]  # checked above
    return ai_suggestion, "ai"
