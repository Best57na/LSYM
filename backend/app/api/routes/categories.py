from fastapi import APIRouter

from app.schemas.category import CATEGORIES, Category

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[Category])
async def list_categories() -> list[Category]:
    """The fixed set of expense categories (public, no sign-in needed)."""
    return CATEGORIES
