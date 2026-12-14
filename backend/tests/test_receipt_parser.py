from datetime import date
from decimal import Decimal

from app.services.receipt_parser import parse_receipt

TODAY = date(2026, 12, 9)

REWE = """
REWE
Markt GmbH
Hauptstr. 12, 10115 Berlin
BANANE                 1,29 B
MILCH 3,5%             1,19 B
BROT                   2,49 B
--------------------------------
SUMME           EUR    4,97
Geg. BAR        EUR   10,00
Rückgeld        EUR    5,03
Steuer   %     Netto   Steuer
B= 7,0%        4,64     0,33
05.12.2026 18:42  Bon-Nr.:1234
"""


def test_parses_typical_german_receipt():
    result = parse_receipt(REWE, today=TODAY)
    assert result.store == "REWE"
    assert result.total_amount == Decimal("4.97")
    assert result.purchase_date == date(2026, 12, 5)


def test_prefers_zu_zahlen_and_ignores_subtotals():
    text = "LIDL\nZwischensumme 12,00\nPfand -0,25\nzu zahlen 11,75\n01.12.26"
    result = parse_receipt(text, today=TODAY)
    assert result.store == "Lidl"
    assert result.total_amount == Decimal("11.75")
    assert result.purchase_date == date(2026, 12, 1)


def test_amount_on_line_after_keyword():
    result = parse_receipt("Bäckerei Schmidt\nGESAMT\n7.40\n", today=TODAY)
    assert result.total_amount == Decimal("7.40")


def test_tolerates_ocr_space_in_amount():
    assert parse_receipt("Summe EUR 23, 45", today=TODAY).total_amount == Decimal("23.45")


def test_unknown_store_falls_back_to_first_text_line():
    result = parse_receipt("12345\nBäckerei Schmidt\nSumme 3,20", today=TODAY)
    assert result.store == "Bäckerei Schmidt"


def test_ignores_invalid_and_future_dates():
    text = "Summe 1,00\n31.02.2026\n24.12.2026\n03.11.2026"
    assert parse_receipt(text, today=TODAY).purchase_date == date(2026, 11, 3)


def test_returns_none_when_nothing_found():
    result = parse_receipt("", today=TODAY)
    assert result.store is None
    assert result.total_amount is None
    assert result.purchase_date is None
