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
    """Store a receipt photo and pre-fill store, total and date via OCR.

    The result is unconfirmed: the user checks the values and confirms with PATCH.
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
    return _get_receipt(db, receipt_id)


@router.get("/{receipt_id}/image", response_class=FileResponse)
def get_receipt_image(
    receipt_id: int,
    db: DbSession,
    settings: SettingsDep,
):
    receipt = _get_receipt(db, receipt_id)
    path = settings.upload_dir / receipt.image_filename
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bild nicht gefunden")
    return FileResponse(path, media_type="image/jpeg")


@router.patch("/{receipt_id}", response_model=ReceiptRead)
def update_receipt(receipt_id: int, payload: ReceiptUpdate, db: DbSession):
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
    receipt = _get_receipt(db, receipt_id)
    (settings.upload_dir / receipt.image_filename).unlink(missing_ok=True)
    db.delete(receipt)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
