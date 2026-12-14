"""Group receipt totals into weekly, monthly or yearly buckets."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from app.schemas import Period, SpendingBucket


def period_start(day: date, period: Period) -> date:
    if period == "week":
        return day - timedelta(days=day.weekday())  # Monday
    if period == "month":
        return day.replace(day=1)
    return day.replace(month=1, day=1)


def aggregate(entries: Iterable[tuple[date, Decimal]], period: Period) -> list[SpendingBucket]:
    totals: dict[date, Decimal] = defaultdict(Decimal)
    counts: dict[date, int] = defaultdict(int)
    for day, amount in entries:
        start = period_start(day, period)
        totals[start] += amount
        counts[start] += 1
    return [
        SpendingBucket(period_start=start, total=totals[start], receipt_count=counts[start])
        for start in sorted(totals, reverse=True)
    ]
