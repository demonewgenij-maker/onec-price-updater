from __future__ import annotations

from decimal import Decimal

import pytest

from pricebot.diff_report import build_diff, render_report
from pricebot.models import MatchResult, NomenclatureRef, PriceChange, PriceItem


def _item(article: str, price: str, series: str = "Classic", color: str = "Red") -> PriceItem:
    return PriceItem(
        article=article,
        name=f"Product {article}",
        series=series,
        color=color,
        unit="pcs",
        price=Decimal(price),
    )


def _ref(guid: str, name: str) -> NomenclatureRef:
    return NomenclatureRef(guid=guid, name=name, series="Classic", color="Red", unit="pcs")


def _result(item: PriceItem, ref: NomenclatureRef | None, ambiguous: bool = False) -> MatchResult:
    return MatchResult(price_item=item, nomenclature=ref, ambiguous=ambiguous)


class TestBuildDiff:
    def test_price_change_detected(self):
        """When the new price differs from the old price, a PriceChange is emitted."""
        item = _item("ART-001", "9.99")
        ref = _ref("guid-1", "Widget Alpha")
        old_prices = {"guid-1": Decimal("8.00")}

        changes = build_diff(old_prices, [_result(item, ref)])

        assert len(changes) == 1
        assert changes[0].old_price == Decimal("8.00")
        assert changes[0].new_price == Decimal("9.99")
        assert changes[0].nomenclature_guid == "guid-1"

    def test_unchanged_price_excluded(self):
        """Items whose price has not changed should not appear in the diff."""
        item = _item("ART-002", "5.00")
        ref = _ref("guid-2", "Widget Beta")
        old_prices = {"guid-2": Decimal("5.00")}

        changes = build_diff(old_prices, [_result(item, ref)])

        assert changes == []

    def test_new_item_has_none_old_price(self):
        """Items not yet in 1C (no existing price entry) appear with old_price=None."""
        item = _item("ART-003", "12.50")
        ref = _ref("guid-3", "Widget Gamma")
        old_prices: dict[str, Decimal] = {}

        changes = build_diff(old_prices, [_result(item, ref)])

        assert len(changes) == 1
        assert changes[0].old_price is None
        assert changes[0].new_price == Decimal("12.50")

    def test_unmatched_items_excluded(self):
        """Items with no match (nomenclature=None) must be excluded from diff."""
        item = _item("ART-999", "1.00")
        changes = build_diff({}, [_result(item, None)])
        assert changes == []

    def test_ambiguous_items_excluded(self):
        """Ambiguous items must not appear in the diff; they need manual resolution."""
        item = _item("ART-888", "7.00")
        ref = _ref("guid-x", "Widget X")
        changes = build_diff({}, [_result(item, ref, ambiguous=True)])
        assert changes == []

    def test_results_sorted_by_name(self):
        """Changes should be sorted alphabetically by nomenclature name."""
        items_refs = [
            (_item("ART-Z", "3.00"), _ref("gz", "Zebra Part")),
            (_item("ART-A", "2.00"), _ref("ga", "Alpha Part")),
        ]
        match_results = [_result(i, r) for i, r in items_refs]
        changes = build_diff({}, match_results)

        names = [c.nomenclature_name for c in changes]
        assert names == sorted(names)


class TestRenderReport:
    def test_render_does_not_raise(self):
        """render_report should not raise on any combination of inputs."""
        changes = [
            PriceChange(
                nomenclature_guid="g1",
                nomenclature_name="Alpha Widget",
                old_price=Decimal("5.00"),
                new_price=Decimal("6.50"),
                article="ART-001",
            )
        ]
        match_results: list[MatchResult] = []
        report = render_report(changes, match_results)
        assert isinstance(report, str)
        assert "Alpha Widget" in report

    def test_render_shows_new_label_for_none_old_price(self):
        """Items with no previous price should be labelled 'NEW' in the report."""
        changes = [
            PriceChange(
                nomenclature_guid="g2",
                nomenclature_name="Beta Widget",
                old_price=None,
                new_price=Decimal("4.00"),
                article="ART-002",
            )
        ]
        report = render_report(changes, [])
        assert "NEW" in report

    def test_render_includes_unmatched_section(self):
        """Unmatched items should appear in a dedicated section."""
        item = _item("ART-MISS", "1.00")
        match_results = [_result(item, None)]
        report = render_report([], match_results)
        assert "UNMATCHED" in report
        assert "ART-MISS" in report

    def test_render_empty_inputs_no_crash(self):
        """Empty changes and empty match_results should produce a valid summary."""
        report = render_report([], [])
        assert "Changes: 0" in report
