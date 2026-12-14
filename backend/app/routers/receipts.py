"""Endpoints for receipts (Kassenbons): upload with OCR, review, confirm and delete."""

import logging
from datetime import date
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import SettingsDep
from app.db import DbSession
from app.models import Receipt
from app.schemas import ReceiptRead, ReceiptUpdate
from app.services.images import InvalidImageError, load_image, save_image
from app.services.ocr import OcrError, TextExtractorDep
from app.services.receipt_parser import parse_receipt

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/receipts", tags=["Kassenbons"])


def _get_receipt(db: Session, receipt_id: int) -> Receipt:
    receipt = db.get(Receipt, receipt_id)
    if receipt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kassenbon nicht gefunden")
    return receipt


@router.get("", response_model=list[ReceiptRead])
def list_receipts(db: DbSession):
    """List all receipts, newest purchase date first.

    Receipts without a date come first, so they are easy to find and fix.

    Args:
        db: Database session.

    Returns:
        All receipts, confirmed or not.
    """
    return db.scalars(
        select(Receipt).order_by(Receipt.purchase_date.desc().nulls_first(), Receipt.id.desc())
    ).all()


# Sync endpoint on purpose: OCR is CPU-bound, so FastAPI runs it in its thread pool.
@router.post("", response_model=ReceiptRead, status_code=status.HTTP_201_CREATED)
def upload_receipt(
    file: Annotated[UploadFile, File()],
    db: DbSession,
    settings: SettingsDep,
    extract_text: TextExtractorDep,
):
    """Upload a receipt photo and read store, total and date from it with OCR.

    Accepts JPEG, PNG or WebP up to 10 MB. The image is saved as a new JPEG without
    metadata. If OCR finds no date, today is used. If OCR fails, the upload still
    works and the fields stay empty.

    The new receipt is not confirmed yet: the user checks the values and confirms
    them with PATCH.

    Args:
        file: The uploaded image (JPEG, PNG or WebP, max. 10 MB).
        db: Database session.
        settings: App settings, e.g. the upload folder and size limit.
        extract_text: The OCR engine that reads text from the image.

    Returns:
        The new, unconfirmed receipt with the values OCR found.

    Raises:
        HTTPException: 413 if the file is larger than 10 MB, 422 if it is not a
            valid JPEG, PNG or WebP image.
    """
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Bild ist zu groß (max. 10 MB)")
    try:
        image = load_image(data)
    except InvalidImageError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Nur JPEG-, PNG- oder WebP-Bilder erlaubt"
        ) from exc

    try:
        text = extract_text(image)
    except OcrError:
        # The upload still succeeds; the user then fills in the fields by hand.
        logger.exception("OCR failed")
        text = ""
    parsed = parse_receipt(text)

    receipt = Receipt(
        store=parsed.store,
        total_amount=parsed.total_amount,
        # No date found on the receipt: suggest today, the user can correct it.
        purchase_date=parsed.purchase_date or date.today(),
        image_filename=save_image(image, settings.upload_dir),
        ocr_text=text,
    )
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    return receipt


@router.get("/{receipt_id}", response_model=ReceiptRead)
def get_receipt(receipt_id: int, db: DbSession):
    """Get one receipt by its id.

    Args:
        receipt_id: Id of the receipt.
        db: Database session.

    Returns:
        The receipt.

    Raises:
        HTTPException: 404 if the receipt does not exist.
    """
    return _get_receipt(db, receipt_id)


@router.get("/{receipt_id}/image", response_class=FileResponse)
def get_receipt_image(
    receipt_id: int,
    db: DbSession,
    settings: SettingsDep,
):
    """Get the stored image of a receipt.

    Args:
        receipt_id: Id of the receipt.
        db: Database session.
        settings: App settings, used to find the upload folder.

    Returns:
        The image as a JPEG file.

    Raises:
        HTTPException: 404 if the receipt or its image file does not exist.
    """
    receipt = _get_receipt(db, receipt_id)
    path = settings.upload_dir / receipt.image_filename
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bild nicht gefunden")
    return FileResponse(path, media_type="image/jpeg")


@router.patch("/{receipt_id}", response_model=ReceiptRead)
def update_receipt(receipt_id: int, payload: ReceiptUpdate, db: DbSession):
    """Change some fields of a receipt, or confirm it.

    Only the fields you send are changed.

    Args:
        receipt_id: Id of the receipt.
        payload: The fields to change.
        db: Database session.

    Returns:
        The updated receipt.

    Raises:
        HTTPException: 404 if the receipt does not exist, 422 if it should be
            confirmed but has no total or no date.
    """
    receipt = _get_receipt(db, receipt_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(receipt, field, value)
    if receipt.confirmed and (receipt.total_amount is None or receipt.purchase_date is None):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Zum Bestätigen werden Betrag und Datum benötigt",
        )
    db.commit()
    db.refresh(receipt)
    return receipt


@router.delete("/{receipt_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_receipt(
    receipt_id: int,
    db: DbSession,
    settings: SettingsDep,
):
    """Delete a receipt and its stored image.

    Args:
        receipt_id: Id of the receipt.
        db: Database session.
        settings: App settings, used to find the upload folder.

    Returns:
        An empty response with status 204.

    Raises:
        HTTPException: 404 if the receipt does not exist.
    """
    receipt = _get_receipt(db, receipt_id)
    (settings.upload_dir / receipt.image_filename).unlink(missing_ok=True)
    db.delete(receipt)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
