from __future__ import annotations

import csv
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pricebot.config import SERIES_MAP
from pricebot.models import PriceItem


def _normalise_series(raw: str) -> str:
    """Resolve supplier series abbreviations to canonical names.

    Falls back to title-casing the raw value so unknown series still round-trip
    without crashing – the matcher will flag them as unmatched rather than
    raising an error.
    """
    return SERIES_MAP.get(raw.strip(), raw.strip().title())


def _normalise_color(raw: str) -> str:
    """Strip whitespace and title-case; colour matching is case-insensitive downstream."""
    return raw.strip().title()


def parse_pricelist(path: str | Path) -> list[PriceItem]:
    """Parse a supplier price-list CSV and return a list of PriceItems.

    Expected columns (order-independent, header required):
        article, name, series, color, unit, price

    Rows with missing or non-numeric price are skipped with a warning rather
    than raising, because real-world price-lists often contain section headers
    or comment rows that should be silently ignored.
    """
    items: list[PriceItem] = []
    path = Path(path)

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for lineno, row in enumerate(reader, start=2):  # start=2: row 1 is header
            try:
                price = Decimal(row["price"].strip())
            except (InvalidOperation, KeyError):
                # Non-data rows (section titles, subtotals) are common in supplier files.
                continue

            items.append(
                PriceItem(
                    article=row["article"].strip(),
                    name=row["name"].strip(),
                    series=_normalise_series(row.get("series", "")),
                    color=_normalise_color(row.get("color", "")),
                    unit=row.get("unit", "pcs").strip(),
                    price=price,
                )
            )

    return items


def get_pricelist_date(path: str | Path) -> datetime:
    """Return the price-list date as the file's last-modified timestamp.

    Using mtime rather than metadata embedded in the file avoids the problem
    of PDF/Excel creation dates reflecting template creation, not the actual
    price revision.
    """
    mtime = os.path.getmtime(path)
    return datetime.fromtimestamp(mtime)
