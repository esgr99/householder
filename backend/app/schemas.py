"""Request and response bodies of the REST API.

Money is a Decimal and is sent as a string ("12.99") so no cents get lost.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ShoppingItemCreate(BaseModel):
    """Data to add a new item to the shopping list.

    Attributes:
        name: Name of the item, 1 to 200 characters.
        quantity: Free-text quantity, e.g. "500 g" or "2 Packungen". May be empty.
    """

    name: str = Field(min_length=1, max_length=200)
    quantity: str = Field(default="", max_length=100)


class ShoppingItemUpdate(BaseModel):
    """Data to change an item. Only the fields you send change.

    Attributes:
        name: New name, 1 to 200 characters.
        quantity: New free-text quantity.
        checked: True to check the item, false to uncheck it.
    """

    name: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=100)
    checked: bool | None = None


class ShoppingItemRead(BaseModel):
    """An item on the shopping list, as the API returns it.

    Attributes:
        id: Id of the item.
        name: Name of the item.
        quantity: Free-text quantity. Empty if none was given.
        checked: True if the item is checked (shown struck through).
        created_at: When the item was added.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    quantity: str
    checked: bool
    created_at: datetime


class ReceiptUpdate(BaseModel):
    """Data to correct or confirm a receipt. Only the fields you send change.

    Attributes:
        store: Name of the store.
        total_amount: Total in euros, at least 0, with up to 2 decimal places.
        purchase_date: Date of the purchase.
        confirmed: True when the user has checked the values. Only confirmed
            receipts count in the spending report.
    """

    store: str | None = Field(default=None, max_length=200)
    total_amount: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    purchase_date: date | None = None
    confirmed: bool | None = None


class ReceiptRead(BaseModel):
    """A receipt, as the API returns it.

    Attributes:
        id: Id of the receipt.
        store: Name of the store, or None if unknown.
        total_amount: Total in euros, or None if unknown.
        purchase_date: Date of the purchase, or None if unknown.
        confirmed: True if the user has checked and confirmed the values.
        ocr_text: The raw text OCR read from the image, to help check the values.
        created_at: When the receipt was uploaded.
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
    """Spending in one week, month or year.

    Attributes:
        period_start: First day of the week (a Monday), month or year.
        total: Sum of all confirmed receipts in this period, in euros.
        receipt_count: Number of confirmed receipts in this period.
    """

    period_start: date
    total: Decimal
    receipt_count: int


class SpendingReport(BaseModel):
    """Spending grouped by week, month or year.

    Attributes:
        period: How the spending is grouped: "week", "month" or "year".
        buckets: One entry per period that has spending, newest first.
    """

    period: Period
    buckets: list[SpendingBucket]
