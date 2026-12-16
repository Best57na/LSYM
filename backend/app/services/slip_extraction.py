"""Read a Thai bank transfer slip or receipt with Claude vision.

Images are processed in memory only: they are sent to the Claude API and dropped when
the request ends. Nothing here logs the image or the model's raw response.
"""

import base64
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from typing import Annotated, Literal

import anthropic
from fastapi import Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.timezone import BANGKOK
from app.schemas.category import CATEGORIES
from app.schemas.slip import SlipExtraction

type ImageMediaType = Literal["image/jpeg", "image/png", "image/webp", "image/gif"]

CATEGORY_GUIDE = "\n".join(f"- {c.id}: {c.description}" for c in CATEGORIES)

SYSTEM_PROMPT = f"""You read photos and screenshots of Thai bank transfer slips (K PLUS, SCB EASY, \
Krungthai NEXT, Bangkok Bank, Krungsri, ttb, MyMo, TrueMoney and others) and shop receipts, \
and extract the payment details for a personal expense tracker.

Rules:
- Read only what is printed. If a field is missing or unreadable, return null; never guess.
- The amount is the total that was paid. On a receipt, use the grand total after discounts \
and VAT, not a subtotal.
- Thai dates often use Buddhist Era years (2569, or a short '69') and Thai month \
abbreviations (ม.ค., ก.พ., มี.ค., เม.ย., พ.ค., มิ.ย., ก.ค., ส.ค., ก.ย., ต.ค., พ.ย., ธ.ค.). \
Convert to Gregorian years (BE - 543).
- Privacy: never output account numbers (full or masked like xxx-x-x1234-x), phone numbers, \
PromptPay IDs, or national ID numbers, in any field.
- For a transfer slip, the merchant is the receiving party; the bank is the sending bank.
- Choose the category from this list:
{CATEGORY_GUIDE}
A transfer to a person's name with no other clue is 'transfer'. Food shops, cafes and \
restaurants paid by PromptPay QR are 'food'."""

# Masked or plain account/phone/ID numbers: runs of digits or x's with optional dashes/spaces.
_ACCOUNT_LIKE = re.compile(r"[\dXx*][\dXx*\- ]{6,}[\dXx*]")
_AMOUNT = re.compile(r"^\d+(\.\d{1,2})?$")


class SlipExtractionError(Exception):
    """Claude could not read the image (refusal, empty output, or API failure)."""


def detect_image_type(data: bytes) -> ImageMediaType | None:
    """Trust the file's bytes, not the client's Content-Type header."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    return None


def strip_account_numbers(text: str | None) -> str | None:
    """Defense in depth: drop anything shaped like an account number the model let through."""
    if text is None:
        return None
    cleaned = " ".join(_ACCOUNT_LIKE.sub(" ", text).split())
    return cleaned or None


def clean_reference(reference: str | None) -> str | None:
    """A transaction reference is one alphanumeric token. Anything masked or spaced is
    not a reference we can trust for duplicate detection."""
    if reference is None:
        return None
    ref = reference.strip()
    return ref if re.fullmatch(r"[A-Za-z0-9]{6,64}", ref) else None


def parse_amount_satang(amount: str | None) -> int | None:
    if amount is None:
        return None
    text = amount.replace(",", "").replace("฿", "").strip()
    if not _AMOUNT.match(text):
        return None
    try:
        satang = int(Decimal(text) * 100)
    except InvalidOperation:
        return None
    return satang if satang > 0 else None


def parse_bangkok_datetime(value: str | None) -> datetime | None:
    """'2026-12-10T14:05' in Bangkok time -> aware datetime (stored as UTC later)."""
    if value is None:
        return None
    try:
        local = datetime.strptime(value.strip()[:16], "%Y-%m-%dT%H:%M")
    except ValueError:
        return None
    return local.replace(tzinfo=BANGKOK)


class SlipExtractor:
    def __init__(self, client: anthropic.AsyncAnthropic, model: str) -> None:
        self.client = client
        self.model = model

    async def extract(self, image: bytes, media_type: ImageMediaType) -> SlipExtraction:
        try:
            response = await self.client.beta.messages.parse(
                model=self.model,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                # Reading one slip is a simple task: low effort keeps it fast and cheap.
                output_config={"effort": "low"},
                output_format=SlipExtraction,
                # If a safety classifier declines, the API retries on a fallback model.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": base64.standard_b64encode(image).decode("ascii"),
                                },
                            },
                            {"type": "text", "text": "Extract the payment details."},
                        ],
                    }
                ],
            )
        except anthropic.APIError as exc:
            raise SlipExtractionError(f"Claude API error: {type(exc).__name__}") from exc

        if response.stop_reason == "refusal" or response.parsed_output is None:
            raise SlipExtractionError("Claude could not read this image")
        return response.parsed_output


@lru_cache
def _anthropic_client(api_key: str) -> anthropic.AsyncAnthropic:
    # Reused across requests so HTTP connections are pooled.
    # Timeout x (retries + 1) stays under the 60 s Vercel function limit.
    return anthropic.AsyncAnthropic(api_key=api_key, max_retries=1, timeout=25.0)


def get_slip_extractor(settings: Annotated[Settings, Depends(get_settings)]) -> SlipExtractor:
    if settings.anthropic_api_key is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Slip scanning is not configured")
    client = _anthropic_client(settings.anthropic_api_key.get_secret_value())
    return SlipExtractor(client, settings.anthropic_model)
