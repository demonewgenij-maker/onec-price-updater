from __future__ import annotations

import logging

from pricebot.models import PriceChange
from pricebot.onec_client import OneCClient

logger = logging.getLogger(__name__)


def write_prices(
    client: OneCClient,
    changes: list[PriceChange],
    *,
    dry_run: bool = True,
) -> None:
    """Apply price changes to 1C, or log them when dry_run is True.

    Dry-run mode is the safe default: it logs every change that *would* be
    applied without touching any data.  Set dry_run=False (via the DRY_RUN
    env-var) only after verifying the diff report looks correct.

    Args:
        client: Authenticated OneCClient instance.
        changes: List of PriceChange records from build_diff().
        dry_run: When True, only log; when False, call client.write_price().
    """
    if not changes:
        logger.info("No price changes to apply.")
        return

    mode = "DRY-RUN" if dry_run else "LIVE"
    logger.info("[%s] Applying %d price change(s).", mode, len(changes))

    for change in changes:
        if dry_run:
            logger.info(
                "[DRY-RUN] Would update %s (%s): %s -> %.2f",
                change.nomenclature_name,
                change.nomenclature_guid,
                change.old_price,
                change.new_price,
            )
        else:
            client.write_price(change.nomenclature_guid, change.new_price)
            logger.info(
                "Updated %s (%s): %s -> %.2f",
                change.nomenclature_name,
                change.nomenclature_guid,
                change.old_price,
                change.new_price,
            )
