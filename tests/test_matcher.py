from __future__ import annotations

from decimal import Decimal

from pricebot.matcher import match_items
from pricebot.models import NomenclatureRef, PriceItem


def _item(name: str, series: str = "Classic", color: str = "Red", article: str = "ART-001") -> PriceItem:
    return PriceItem(
        article=article,
        name=name,
        series=series,
        color=color,
        unit="pcs",
        price=Decimal("5.00"),
    )


def _ref(guid: str, name: str, series: str = "Classic", color: str = "Red") -> NomenclatureRef:
    return NomenclatureRef(guid=guid, name=name, series=series, color=color, unit="pcs")


class TestExactMatch:
    def test_exact_name_match(self):
        """Item whose name exactly matches a single ref should resolve confidently."""
        items = [_item("Classic Ridge Cap")]
        refs = [_ref("guid-1", "Classic Ridge Cap")]

        results = match_items(items, refs)

        assert len(results) == 1
        assert results[0].nomenclature is not None
        assert results[0].nomenclature.guid == "guid-1"
        assert not results[0].ambiguous

    def test_match_is_case_insensitive(self):
        """Matcher should be case-insensitive for both item and ref names."""
        items = [_item("classic ridge cap")]
        refs = [_ref("guid-1", "Classic Ridge Cap")]

        results = match_items(items, refs)
        assert results[0].nomenclature is not None


class TestSeriesAndColorFiltering:
    def test_no_match_wrong_series(self):
        """Ref with different series must not be matched, even with identical name."""
        items = [_item("Ridge Cap", series="Classic")]
        refs = [_ref("guid-1", "Ridge Cap", series="Premium")]

        results = match_items(items, refs)
        assert results[0].nomenclature is None

    def test_no_match_wrong_color(self):
        """Ref with different color must not be matched."""
        items = [_item("Ridge Cap", color="Red")]
        refs = [_ref("guid-1", "Ridge Cap", color="Brown")]

        results = match_items(items, refs)
        assert results[0].nomenclature is None

    def test_match_respects_both_series_and_color(self):
        """Only the ref matching both series AND color should win."""
        items = [_item("Ridge Cap", series="Classic", color="Red")]
        refs = [
            _ref("wrong-1", "Ridge Cap", series="Classic", color="Brown"),
            _ref("right-1", "Ridge Cap", series="Classic", color="Red"),
        ]

        results = match_items(items, refs)
        assert results[0].nomenclature is not None
        assert results[0].nomenclature.guid == "right-1"


class TestAmbiguity:
    def test_ambiguous_when_two_refs_equally_match(self):
        """Two refs with identical name/series/color → ambiguous, no match returned."""
        items = [_item("Ridge Cap")]
        refs = [
            _ref("guid-a", "Ridge Cap"),
            _ref("guid-b", "Ridge Cap"),
        ]

        results = match_items(items, refs)
        assert results[0].nomenclature is None
        assert results[0].ambiguous
        assert len(results[0].ambiguous_candidates) == 2

    def test_not_ambiguous_when_only_one_match(self):
        """A clearly better name match should not be flagged as ambiguous."""
        items = [_item("Classic Ridge Cap Deluxe")]
        refs = [
            _ref("guid-1", "Classic Ridge Cap Deluxe"),   # perfect match
            _ref("guid-2", "Classic Ridge Cap"),           # partial match
        ]

        results = match_items(items, refs)
        assert results[0].nomenclature is not None
        assert results[0].nomenclature.guid == "guid-1"
        assert not results[0].ambiguous


class TestNoMatch:
    def test_no_match_when_nomenclature_empty(self):
        """With an empty catalogue every item should return no match."""
        items = [_item("Ridge Cap")]
        results = match_items(items, [])
        assert results[0].nomenclature is None
        assert not results[0].ambiguous

    def test_no_match_below_similarity_threshold(self):
        """A ref that shares only a tiny fraction of tokens should not match."""
        items = [_item("Classic Ridge Cap")]
        # Only the word "cap" is shared — Jaccard will be very low.
        refs = [_ref("guid-1", "cap x y z a b c d e f g")]

        results = match_items(items, refs)
        assert results[0].nomenclature is None
