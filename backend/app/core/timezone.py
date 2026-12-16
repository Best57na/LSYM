from datetime import UTC, date, datetime, timedelta, timezone

# Thailand has no daylight saving time, so a fixed UTC+7 offset is exact and avoids
# depending on the OS time zone database (missing on Windows without `tzdata`).
BANGKOK = timezone(timedelta(hours=7), name="Asia/Bangkok")
BANGKOK_TZ_NAME = "Asia/Bangkok"  # for MongoDB date operators, which have their own tz data


def month_range_utc(month: str) -> tuple[datetime, datetime]:
    """'2026-12' -> [start, end) of that month in Bangkok time, as UTC datetimes."""
    year, mon = (int(part) for part in month.split("-"))
    start = datetime(year, mon, 1, tzinfo=BANGKOK)
    end = datetime(year + mon // 12, mon % 12 + 1, 1, tzinfo=BANGKOK)
    return start.astimezone(UTC), end.astimezone(UTC)


def current_month() -> str:
    return datetime.now(BANGKOK).strftime("%Y-%m")


def bangkok_date(moment: datetime) -> date:
    return moment.astimezone(BANGKOK).date()
