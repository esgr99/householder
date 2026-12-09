from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ShoppingItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    quantity: str = Field(default="", max_length=100)


class ShoppingItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=100)
    checked: bool | None = None


class ShoppingItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    quantity: str
    checked: bool
    created_at: datetime


class ReceiptUpdate(BaseModel):
    store: str | None = Field(default=None, max_length=200)
    total_amount: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    purchase_date: date | None = None
    confirmed: bool | None = None


class ReceiptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store: str | None
    total_amount: Decimal | None
    purchase_date: date | None
    confirmed: bool
    ocr_text: str
    created_at: datetime


Period = Literal["week", "month", "year"]


class SpendingBucket(BaseModel):
    period_start: date
    total: Decimal
    receipt_count: int


class SpendingReport(BaseModel):
    period: Period
    buckets: list[SpendingBucket]
