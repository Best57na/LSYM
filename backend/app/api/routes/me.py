from fastapi import APIRouter

from app.core.auth import CurrentUserId
from app.schemas.user import MeResponse

router = APIRouter(tags=["auth"])


@router.get("/me", response_model=MeResponse)
async def me(user_id: CurrentUserId) -> MeResponse:
    """Who am I? Handy for checking that the frontend sends a valid Clerk token."""
    return MeResponse(user_id=user_id)
