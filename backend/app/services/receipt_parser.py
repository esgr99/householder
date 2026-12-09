"""Pull store, total and date out of raw OCR text from a (mostly German) receipt.

Pure functions only: no I/O, so every rule here can be unit-tested with plain strings.
OCR output is noisy, so each extractor returns None rather than guessing wildly;
the user corrects missing or wrong values in the UI.
"""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

# Checked in this order: the first keyword that appears on a line together with an amount wins.
TOTAL_KEYWORDS = ("zu zahlen", "gesamtbetrag", "summe", "gesamt", "total")
# Lines that contain a total keyword but are not the grand total.
TOTAL_EXCLUDE = ("zwischen", "mwst", "netto", "steuer", "brutto")

# "12,99", "12.99", OCR-style "12, 99". Not part of a longer number.
AMOUNT_RE = re.compile(r"(?<![\d.,])(\d{1,4})\s?[,.]\s?(\d{2})(?![\d])")
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})(?!\d)")

# Lower-case pattern -> display name. Matched as whole words near the top of the receipt.
KNOWN_STORES = {
    "aldi": "Aldi",
    "lidl": "Lidl",
    "rewe": "REWE",
    "edeka": "EDEKA",
    "kaufland": "Kaufland",
    "netto": "Netto",
    "penny": "Penny",
    "norma": "Norma",
    "globus": "Globus",
    "tegut": "tegut",
    "marktkauf": "Marktkauf",
    "rossmann": "Rossmann",
    "dm": "dm",
    "müller": "Müller",
    "alnatura": "Alnatura",
    "denns": "denn's",
}
STORE_SEARCH_LINES = 10
FALLBACK_STORE_LINES = 5


@dataclass(frozen=True)
class ParsedReceipt:
    store: str | None
    total_amount: Decimal | None
    purchase_date: date | None


def parse_receipt(text: str, today: date | None = None) -> ParsedReceipt:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return ParsedReceipt(
        store=extract_store(lines),
        total_amount=extract_total(lines),
        purchase_date=extract_date(lines, today or date.today()),
    )


def _amounts(line: str) -> list[Decimal]:
    return [Decimal(f"{euros}.{cents}") for euros, cents in AMOUNT_RE.findall(line)]


def extract_total(lines: list[str]) -> Decimal | None:
    lowered = [line.casefold() for line in lines]
    for keyword in TOTAL_KEYWORDS:
        for i, line in enumerate(lowered):
            if keyword not in line or any(ex in line for ex in TOTAL_EXCLUDE):
                continue
            amounts = _amounts(line)
            # OCR sometimes puts the amount on the line below the keyword.
            if not amounts and i + 1 < len(lines):
                amounts = _amounts(lines[i + 1])
            if amounts:
                return amounts[-1]
    return None


def extract_date(lines: list[str], today: date) -> date | None:
    for line in lines:
        for day, month, year in DATE_RE.findall(line):
            full_year = int(year) + 2000 if len(year) == 2 else int(year)
            try:
                found = date(full_year, int(month), int(day))
            except ValueError:
                continue
            if date(2000, 1, 1) <= found <= today:
                return found
    return None


def extract_store(lines: list[str]) -> str | None:
    head = lines[:STORE_SEARCH_LINES]
    for line in head:
        lowered = line.casefold()
        for pattern, name in KNOWN_STORES.items():
            if re.search(rf"\b{re.escape(pattern)}\b", lowered):
                return name
    # Unknown store: the name is usually the first mostly-alphabetic line.
    for line in lines[:FALLBACK_STORE_LINES]:
        letters = sum(ch.isalpha() for ch in line)
        if letters >= 3 and letters / len(line) >= 0.6:
            return line[:200]
    return None
