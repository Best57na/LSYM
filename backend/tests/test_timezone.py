from datetime import UTC, datetime

from app.core.timezone import month_range_utc


def test_month_range_is_bangkok_month_in_utc() -> None:
    start, end = month_range_utc("2026-12")
    # Midnight on 1 Dec in Bangkok is 17:00 on 30 Nov in UTC.
    assert start == datetime(2026, 11, 30, 17, tzinfo=UTC)
    assert end == datetime(2026, 12, 31, 17, tzinfo=UTC)


def test_month_range_handles_february() -> None:
    start, end = month_range_utc("2028-02")
    assert (end - start).days == 29  # leap year
