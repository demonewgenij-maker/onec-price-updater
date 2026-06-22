from __future__ import annotations

from decimal import Decimal

from pricebot.models import MatchResult, PriceChange


def build_diff(
    old_prices: dict[str, Decimal],
    match_results: list[MatchResult],
) -> list[PriceChange]:
    """Compute which prices have changed or are new.

    Only confident matches (nomenclature is not None, ambiguous is False)
    are included.  Unchanged prices (old == new) are silently dropped so the
    diff report stays focused on actionable items.

    Args:
        old_prices: Current prices in 1C, keyed by nomenclature GUID.
        match_results: Output of matcher.match_items().

    Returns:
        A list of PriceChange records sorted by nomenclature name.
    """
    changes: list[PriceChange] = []

    for result in match_results:
        if result.nomenclature is None or result.ambiguous:
            continue  # Unmatched / ambiguous → skip; surfaced separately in report

        ref = result.nomenclature
        new_price = result.price_item.price
        old_price = old_prices.get(ref.guid)

        if old_price is not None and old_price == new_price:
            continue  # No change

        changes.append(
            PriceChange(
                nomenclature_guid=ref.guid,
                nomenclature_name=ref.name,
                old_price=old_price,
                new_price=new_price,
                article=result.price_item.article,
            )
        )

    return sorted(changes, key=lambda c: c.nomenclature_name)


def render_report(
    changes: list[PriceChange],
    match_results: list[MatchResult],
) -> str:
    """Produce a human-readable price-update report.

    Sections:
    - Summary line
    - Changes table (old → new price per item)
    - Unmatched items (no confident match)
    - Ambiguous items (need manual review)
    """
    lines: list[str] = []

    unmatched = [r for r in match_results if r.nomenclature is None and not r.ambiguous]
    ambiguous = [r for r in match_results if r.ambiguous]

    lines.append("=" * 60)
    lines.append("PRICE UPDATE REPORT")
    lines.append("=" * 60)
    lines.append(
        f"Changes: {len(changes)}  |  "
        f"Unmatched: {len(unmatched)}  |  "
        f"Ambiguous: {len(ambiguous)}"
    )
    lines.append("")

    if changes:
        lines.append("PRICE CHANGES")
        lines.append("-" * 60)
        for c in changes:
            old_str = f"{c.old_price:.2f}" if c.old_price is not None else "NEW"
            lines.append(
                f"  {c.nomenclature_name:<35} "
                f"{old_str:>8} -> {c.new_price:.2f}  [{c.article}]"
            )
        lines.append("")

    if unmatched:
        lines.append("UNMATCHED (no 1C entry found)")
        lines.append("-" * 60)
        for r in unmatched:
            pi = r.price_item
            lines.append(f"  {pi.article}  {pi.name}  ({pi.series} / {pi.color})")
        lines.append("")

    if ambiguous:
        lines.append("AMBIGUOUS (multiple 1C candidates — manual review needed)")
        lines.append("-" * 60)
        for r in ambiguous:
            pi = r.price_item
            candidates = ", ".join(c.name for c in r.ambiguous_candidates)
            lines.append(f"  {pi.article}  {pi.name}  ->  [{candidates}]")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)
