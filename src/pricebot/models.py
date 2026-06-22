from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class PriceItem:
    """One line from the supplier price-list after parsing."""

    article: str          # Supplier article number, e.g. "ACR-CL-001"
    name: str             # Human-readable product name
    series: str           # Canonical series name, e.g. "Classic"
    color: str            # Canonical color name, e.g. "Red"
    unit: str             # Unit of measure, e.g. "pcs" or "m"
    price: Decimal        # Price in the supplier's currency


@dataclass(frozen=True)
class NomenclatureRef:
    """Lightweight reference to a 1C nomenclature record."""

    guid: str             # 1C internal GUID
    name: str             # Display name in 1C
    series: str
    color: str
    unit: str


@dataclass
class MatchResult:
    """Outcome of matching one PriceItem against the 1C nomenclature catalogue."""

    price_item: PriceItem
    nomenclature: NomenclatureRef | None  # None means no confident match was found
    # True when multiple nomenclature entries could plausibly match.
    ambiguous: bool = False
    ambiguous_candidates: list[NomenclatureRef] = field(default_factory=list)


@dataclass
class PriceChange:
    """Represents a price update that should be (or was) applied."""

    nomenclature_guid: str
    nomenclature_name: str
    old_price: Decimal | None   # None if the item is new (no existing price in 1C)
    new_price: Decimal
    article: str                # Supplier article, kept for traceability
