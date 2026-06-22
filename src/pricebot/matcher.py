from __future__ import annotations

from pricebot.models import MatchResult, NomenclatureRef, PriceItem


def _key(series: str, color: str, name_tokens: frozenset[str]) -> tuple[str, str, frozenset[str]]:
    """Composite match key: (series, color, significant name tokens)."""
    return (series.lower(), color.lower(), name_tokens)


def _tokenise(name: str) -> frozenset[str]:
    """Split a product name into a set of lowercase tokens.

    Using a set (not a sequence) makes matching order-independent, which is
    important because supplier names often reorder words vs. 1C names.
    Stop-words like 'the', 'and' are omitted to reduce noise.
    """
    stop = {"the", "and", "for", "of", "a", "an"}
    return frozenset(w for w in name.lower().split() if w not in stop)


def _score(item_tokens: frozenset[str], ref_tokens: frozenset[str]) -> float:
    """Jaccard similarity between two token sets.

    Returns a float in [0, 1].  1.0 = identical token sets.
    A threshold of 0.5 is used downstream to decide if a candidate is credible.
    """
    if not item_tokens and not ref_tokens:
        return 1.0
    intersection = len(item_tokens & ref_tokens)
    union = len(item_tokens | ref_tokens)
    return intersection / union if union else 0.0


_SCORE_THRESHOLD = 0.5   # Below this, the candidate is too dissimilar to trust.


def match_items(
    items: list[PriceItem],
    nomenclature: list[NomenclatureRef],
) -> list[MatchResult]:
    """Match each PriceItem to the best NomenclatureRef by series + color + name.

    Strategy:
    1. Filter candidates whose series and color both match exactly.
    2. Among those, rank by Jaccard name similarity.
    3. If exactly one candidate exceeds the threshold → confident match.
    4. If multiple candidates share the top score → mark as ambiguous (human review needed).
    5. If no candidate exceeds threshold → no match (None).

    Ambiguous results are NOT silently resolved; they are surfaced in the diff
    report so that the operator can extend SERIES_MAP or add an article override.
    """
    results: list[MatchResult] = []

    for item in items:
        item_tokens = _tokenise(item.name)

        candidates = [
            ref for ref in nomenclature
            if ref.series.lower() == item.series.lower()
            and ref.color.lower() == item.color.lower()
        ]

        if not candidates:
            results.append(MatchResult(price_item=item, nomenclature=None))
            continue

        scored = [(ref, _score(item_tokens, _tokenise(ref.name))) for ref in candidates]
        scored.sort(key=lambda x: x[1], reverse=True)

        best_ref, best_score = scored[0]

        if best_score < _SCORE_THRESHOLD:
            results.append(MatchResult(price_item=item, nomenclature=None))
            continue

        # Check for ties at the top score — ties mean ambiguity.
        top_candidates = [ref for ref, s in scored if s == best_score]
        if len(top_candidates) > 1:
            results.append(
                MatchResult(
                    price_item=item,
                    nomenclature=None,
                    ambiguous=True,
                    ambiguous_candidates=top_candidates,
                )
            )
        else:
            results.append(MatchResult(price_item=item, nomenclature=best_ref))

    return results
