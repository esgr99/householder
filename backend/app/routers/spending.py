"""Endpoint for the spending report (Ausgaben)."""

from fastapi import APIRouter
from sqlalchemy import select

from app.db import DbSession
from app.models import Receipt
from app.schemas import Period, SpendingReport
from app.services.spending import aggregate

router = APIRouter(prefix="/spending", tags=["Ausgaben"])


@router.get("", response_model=SpendingReport)
def spending_report(db: DbSession, period: Period = "month"):
    """Show how much was spent per week, month or year, newest first.

    Only confirmed receipts with a total and a date count.

    Args:
        db: Database session.
        period: How to group the spending: "week" (starting Monday), "month" or
            "year". Default is "month".

    Returns:
        One total per week, month or year that has spending, newest first.
    """
    rows = db.execute(
        select(Receipt.purchase_date, Receipt.total_amount).where(
            Receipt.confirmed.is_(True),
            Receipt.purchase_date.is_not(None),
            Receipt.total_amount.is_not(None),
        )
    ).all()
    return SpendingReport(period=period, buckets=aggregate(rows, period))
