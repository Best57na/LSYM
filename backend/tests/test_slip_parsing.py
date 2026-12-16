from datetime import UTC, datetime

import pytest

from app.services.slip_extraction import (
    clean_reference,
    detect_image_type,
    parse_amount_satang,
    parse_bangkok_datetime,
    strip_account_numbers,
)


@pytest.mark.parametrize(
    ("text", "satang"),
    [("1250.00", 125_000), ("1,250.5", 125_050), ("฿89", 8_900), ("0.01", 1)],
)
def test_parse_amount_satang(text: str, satang: int) -> None:
    assert parse_amount_satang(text) == satang


@pytest.mark.parametrize("text", [None, "", "abc", "12.345", "-5.00", "0.00"])
def test_parse_amount_rejects_bad_values(text: str | None) -> None:
    assert parse_amount_satang(text) is None


def test_parse_bangkok_datetime_converts_to_utc() -> None:
    parsed = parse_bangkok_datetime("2026-12-10T14:05")
    assert parsed is not None
    assert parsed.astimezone(UTC) == datetime(2026, 12, 10, 7, 5, tzinfo=UTC)
    assert parse_bangkok_datetime("10 ธ.ค. 69") is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ร้านส้มตำนัว", "ร้านส้มตำนัว"),
        ("Somchai J. xxx-x-x1234-x", "Somchai J."),
        ("Cafe 081-234-5678", "Cafe"),
        ("1234567890", None),
        (None, None),
    ],
)
def test_strip_account_numbers(text: str | None, expected: str | None) -> None:
    assert strip_account_numbers(text) == expected


def test_clean_reference() -> None:
    assert clean_reference(" 015344123456ABC12345 ") == "015344123456ABC12345"
    assert clean_reference("xxx-x-x1234-x") is None
    assert clean_reference("12") is None


def test_detect_image_type() -> None:
    assert detect_image_type(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert detect_image_type(b"\x89PNG\r\n\x1a\nrest") == "image/png"
    assert detect_image_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert detect_image_type(b"%PDF-1.7") is None
