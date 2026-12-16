from pydantic import BaseModel, Field

from app.core.auth import Plan


class UsageResponse(BaseModel):
    plan: Plan
    month: str = Field(description="Bangkok calendar month, e.g. '2026-12'")
    scans_used: int
    scans_limit: int | None = Field(description="Scans allowed this month; null means no limit")
