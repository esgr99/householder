"""Request and response bodies of the REST API.

Money is a Decimal and is sent as a string ("12.99") so no cents get lost.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ShoppingItemCreate(BaseModel):
    """Data to add a new item to the shopping list. The quantity is free text, e.g. "500 g"."""

    name: str = Field(min_length=1, max_length=200)
    quantity: str = Field(default="", max_length=100)


class ShoppingItemUpdate(BaseModel):
    """Data to change an item. Every field is optional; only the fields you send change."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=100)
    checked: bool | None = None


class ShoppingItemRead(BaseModel):
    """An item on the shopping list, as the API returns it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    quantity: str
    checked: bool
    created_at: datetime


class ReceiptUpdate(BaseModel):
    """Data to correct or confirm a receipt. Only the fields you send change.

    Set `confirmed` to true when the values are correct; only confirmed receipts
    count in the spending report.
    """

    store: str | None = Field(default=None, max_length=200)
    total_amount: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    purchase_date: date | None = None
    confirmed: bool | None = None


class ReceiptRead(BaseModel):
    """A receipt, as the API returns it.

    `ocr_text` is the raw text OCR read from the image, to help check the values.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    store: str | None
    total_amount: Decimal | None
    purchase_date: date | None
    confirmed: bool
    ocr_text: str
    created_at: datetime


# How to group spending: by week (starting Monday), month or year.
Period = Literal["week", "month", "year"]


class SpendingBucket(BaseModel):
    """Spending in one week, month or year, which starts on `period_start`."""

    period_start: date
    total: Decimal
    receipt_count: int


class SpendingReport(BaseModel):
    """Spending grouped by week, month or year, newest first."""

    period: Period
    buckets: list[SpendingBucket]
