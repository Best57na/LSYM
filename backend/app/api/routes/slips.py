from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.routes.usage import scan_limit
from app.core.auth import CurrentUserDep
from app.core.config import Settings, get_settings
from app.core.timezone import current_month
from app.db.expenses import ExpenseRepo
from app.db.scan_usage import ScanUsageRepo
from app.schemas.slip import SlipScanResult
from app.services.categorization import choose_category
from app.services.slip_extraction import (
    SlipExtractionError,
    SlipExtractor,
    clean_reference,
    detect_image_type,
    get_slip_extractor,
    parse_amount_satang,
    parse_bangkok_datetime,
    strip_account_numbers,
)

router = APIRouter(prefix="/slips", tags=["slips"])


@router.post("/scan", response_model=SlipScanResult)
async def scan_slip(
    user: CurrentUserDep,
    repo: ExpenseRepo,
    usage: ScanUsageRepo,
    settings: Annotated[Settings, Depends(get_settings)],
    extractor: Annotated[SlipExtractor, Depends(get_slip_extractor)],
    file: Annotated[UploadFile, File(description="Slip or receipt image (JPEG, PNG, WebP, GIF)")],
) -> SlipScanResult:
    """Read a slip with Claude and suggest an expense. Nothing is saved: the user reviews
    the result and then calls POST /expenses. The image is never stored."""
    # Read one byte past the limit so an oversized upload is detected without reading it all.
    image = await file.read(settings.slip_max_bytes + 1)
    await file.close()
    if not image:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The uploaded file is empty")
    if len(image) > settings.slip_max_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Image is too large")
    media_type = detect_image_type(image)
    if media_type is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Upload a JPEG, PNG, WebP or GIF image"
        )

    # Count the scan before calling Claude, so the limit holds even for parallel uploads.
    month = current_month()
    if not await usage.try_reserve(user.id, month, scan_limit(user.plan, settings)):
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"You have used all {settings.free_scan_limit} free scans this month. "
            "Upgrade to Pro for unlimited scans.",
        )

    try:
        extraction = await extractor.extract(image, media_type)
    except SlipExtractionError as exc:
        await usage.release(user.id, month)  # a failed read doesn't count
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Could not read the slip. Please try again."
        ) from exc
    finally:
        del image  # process in memory only

    if extraction.document_type == "other":
        await usage.release(user.id, month)
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "This doesn't look like a bank slip or receipt",
        )

    merchant = strip_account_numbers(extraction.merchant)
    reference = clean_reference(extraction.reference)
    category, category_source = await choose_category(
        repo, user.id, merchant, extraction.suggested_category
    )
    return SlipScanResult(
        document_type=extraction.document_type,
        amount_satang=parse_amount_satang(extraction.amount),
        occurred_at=parse_bangkok_datetime(extraction.occurred_at),
        bank=extraction.bank,
        merchant=merchant,
        reference=reference,
        category=category,
        category_source=category_source,
        duplicate=bool(reference) and await repo.has_reference(user.id, reference or ""),
    )
