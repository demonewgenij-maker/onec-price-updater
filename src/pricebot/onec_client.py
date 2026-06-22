from __future__ import annotations

from decimal import Decimal

import requests

from pricebot.config import ONEC_BASE_URL, ONEC_TOKEN
from pricebot.models import NomenclatureRef
from pricebot.retry import TransientError, retry_on_transient

_TRANSIENT_STATUS = frozenset({404, 429, 500, 502, 503, 504})


class OneCClient:
    """HTTP client for the 1C/1Enterprise HTTP-service that manages prices.

    The 1C side is expected to expose three endpoints (paths are configurable
    via ONEC_BASE_URL):
        GET  /nomenclature        -> [{guid, name, series, color, unit}, ...]
        GET  /prices              -> [{guid, price}, ...]
        POST /prices/{guid}       -> {ok: true}   (body: {"price": <decimal>})

    Authentication uses a Bearer token.  Requests are retried automatically on
    transient server errors (see retry.py).
    """

    def __init__(
        self,
        base_url: str = ONEC_BASE_URL,
        token: str = ONEC_TOKEN,
        timeout: int = 30,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers["Authorization"] = f"Bearer {token}"
        self._session.headers["Accept"] = "application/json"
        self._timeout = timeout

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get(self, path: str) -> list[dict]:
        url = f"{self._base}/{path.lstrip('/')}"

        def _call() -> list[dict]:
            resp = self._session.get(url, timeout=self._timeout)
            if resp.status_code in _TRANSIENT_STATUS:
                raise TransientError(f"GET {url} -> {resp.status_code}", resp.status_code)
            resp.raise_for_status()
            return resp.json()

        return retry_on_transient(_call)

    def _post(self, path: str, payload: dict) -> None:
        url = f"{self._base}/{path.lstrip('/')}"

        def _call() -> None:
            resp = self._session.post(url, json=payload, timeout=self._timeout)
            if resp.status_code in _TRANSIENT_STATUS:
                raise TransientError(f"POST {url} -> {resp.status_code}", resp.status_code)
            resp.raise_for_status()

        retry_on_transient(_call)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fetch_nomenclature(self) -> list[NomenclatureRef]:
        """Return all nomenclature entries from 1C."""
        rows = self._get("/nomenclature")
        return [
            NomenclatureRef(
                guid=r["guid"],
                name=r["name"],
                series=r.get("series", ""),
                color=r.get("color", ""),
                unit=r.get("unit", "pcs"),
            )
            for r in rows
        ]

    def fetch_prices(self) -> dict[str, Decimal]:
        """Return current prices as {guid: price}."""
        rows = self._get("/prices")
        return {r["guid"]: Decimal(str(r["price"])) for r in rows}

    def write_price(self, guid: str, price: Decimal) -> None:
        """Update the purchase price for a single nomenclature entry."""
        self._post(f"/prices/{guid}", {"price": str(price)})
