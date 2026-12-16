from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from app.schemas.bank import BankCode
from app.schemas.category import CategoryId
from app.schemas.expense import CategorySource

type DocumentType = Literal["bank_transfer_slip", "receipt", "other"]


class SlipExtraction(BaseModel):
    """What Claude returns for one image (structured output schema).

    Amounts and dates are strings so the model never does float or time zone math;
    the service converts them to satang and UTC.
    """

    document_type: DocumentType = Field(
        description="bank_transfer_slip for a Thai bank/e-wallet transfer slip, receipt for a "
        "shop or e-commerce receipt or tax invoice, other for anything else"
    )
    amount: str | None = Field(
        description="Total amount paid in baht as digits with an optional 2-digit decimal part, "
        "no commas or currency symbol, e.g. '1250.00'. null if not readable"
    )
    occurred_at: str | None = Field(
        description="Payment date and time in Thailand local time as 'YYYY-MM-DDTHH:MM', with the "
        "year in the Gregorian calendar (convert Buddhist Era years: 2569 or '69' -> 2026). "
        "Use 00:00 if only the date is shown. null if no date"
    )
    bank: BankCode | None = Field(
        description="The bank or e-wallet the payment was made from (the slip's issuer). "
        "null for receipts or if unknown"
    )
    merchant: str | None = Field(
        description="The recipient's or store's display name exactly as printed (Thai or "
        "English). Never include an account number, phone number or PromptPay ID. "
        "null if not shown"
    )
    reference: str | None = Field(
        description="The transaction reference / ref no. printed on the slip, e.g. "
        "'015344123456ABC12345'. null if none. Never an account number"
    )
    suggested_category: CategoryId = Field(
        description="The best expense category for this payment, judged from the recipient, "
        "items and any memo"
    )


class SlipScanResult(BaseModel):
    """A suggested expense for the user to confirm or edit. Nothing is saved yet."""

    document_type: DocumentType
    amount_satang: int | None
    occurred_at: AwareDatetime | None
    bank: BankCode | None
    merchant: str | None
    reference: str | None
    category: CategoryId
    category_source: CategorySource
    # True when an expense with this slip reference is already saved.
    duplicate: bool
