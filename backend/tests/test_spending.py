from datetime import date
from decimal import Decimal

from app.services.spending import aggregate, period_start


def test_period_start():
    wednesday = date(2026, 12, 9)
    assert period_start(wednesday, "week") == date(2026, 12, 7)
    assert period_start(wednesday, "month") == date(2026, 12, 1)
    assert period_start(wednesday, "year") == date(2026, 1, 1)


def test_aggregate_groups_and_sorts_newest_first():
    entries = [
        (date(2026, 11, 30), Decimal("10.00")),
        (date(2026, 12, 2), Decimal("5.50")),
        (date(2026, 12, 9), Decimal("4.50")),
    ]
    buckets = aggregate(entries, "month")
    assert [(b.period_start, b.total, b.receipt_count) for b in buckets] == [
        (date(2026, 12, 1), Decimal("10.00"), 2),
        (date(2026, 11, 1), Decimal("10.00"), 1),
    ]
