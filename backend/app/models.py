from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class ShoppingItem(Base):
    """An entry on the household's single shared shopping list."""

    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    # Free text on purpose ("2 Packungen", "500 g", "ein Bund").
    quantity: Mapped[str] = mapped_column(String(100), default="")
    checked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Receipt(Base):
    """A photographed receipt. OCR fills the fields; the user reviews and confirms them."""

    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(primary_key=True)
    store: Mapped[str | None] = mapped_column(String(200))
    total_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    purchase_date: Mapped[date | None] = mapped_column(Date)
    # Only confirmed receipts count towards the spending analysis.
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    image_filename: Mapped[str] = mapped_column(String(100))
    ocr_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
