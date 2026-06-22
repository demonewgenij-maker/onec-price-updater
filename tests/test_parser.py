from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from pricebot.parser import parse_pricelist

# Resolve the sample CSV regardless of where pytest is invoked from.
SAMPLE_CSV = Path(__file__).parent.parent / "sample_data" / "pricelist_example.csv"


def test_parse_returns_correct_row_count():
    """All 14 data rows in the sample CSV should be parsed."""
    items = parse_pricelist(SAMPLE_CSV)
    assert len(items) == 14


def test_parse_first_row_fields():
    """Spot-check fields of the first row."""
    items = parse_pricelist(SAMPLE_CSV)
    first = items[0]
    assert first.article == "ACR-CL-001"
    assert first.name == "Classic Ridge Cap"
    assert first.series == "Classic"
    assert first.color == "Red"
    assert first.unit == "pcs"
    assert first.price == Decimal("4.50")


def test_parse_decimal_price():
    """Prices should be Decimal, not float, to avoid rounding errors."""
    items = parse_pricelist(SAMPLE_CSV)
    for item in items:
        assert isinstance(item.price, Decimal)


def test_parse_skips_invalid_price_rows(tmp_path: Path):
    """Rows with non-numeric price (e.g. section headers) are silently skipped."""
    csv_content = (
        "article,name,series,color,unit,price\n"
        "X-001,Widget,Classic,Red,pcs,PRICE\n"   # invalid price
        "X-002,Gadget,Premium,Brown,pcs,9.99\n"  # valid
    )
    f = tmp_path / "test.csv"
    f.write_text(csv_content, encoding="utf-8")

    items = parse_pricelist(f)
    assert len(items) == 1
    assert items[0].article == "X-002"


def test_parse_series_normalisation(tmp_path: Path):
    """Series abbreviations in SERIES_MAP should be expanded."""
    csv_content = (
        "article,name,series,color,unit,price\n"
        "X-003,Cap,CL,Red,pcs,5.00\n"   # "CL" -> "Classic"
    )
    f = tmp_path / "series.csv"
    f.write_text(csv_content, encoding="utf-8")

    items = parse_pricelist(f)
    assert items[0].series == "Classic"
