from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.auth import CurrentUserDep
from app.core.config import Settings, get_settings
from app.core.timezone import current_month
from app.db.scan_usage import ScanUsageRepo
from app.schemas.usage import UsageResponse

router = APIRouter(prefix="/usage", tags=["usage"])


def scan_limit(plan: str, settings: Settings) -> int | None:
    return None if plan == "pro" else settings.free_scan_limit


@router.get("", response_model=UsageResponse)
async def get_usage(
    user: CurrentUserDep,
    usage: ScanUsageRepo,
    settings: Annotated[Settings, Depends(get_settings)],
) -> UsageResponse:
    """The caller's plan and slip scans used this Bangkok month."""
    month = current_month()
    return UsageResponse(
        plan=user.plan,
        month=month,
        scans_used=await usage.count(user.id, month),
        scans_limit=scan_limit(user.plan, settings),
    )
