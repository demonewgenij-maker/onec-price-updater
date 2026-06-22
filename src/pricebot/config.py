from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

# --- 1C connection ---
ONEC_BASE_URL: str = os.getenv("ONEC_BASE_URL", "http://localhost/demo-base/hs/prices")
ONEC_TOKEN: str = os.getenv("ONEC_TOKEN", "")

# Dry-run is ON by default so an accidental first run never writes real data.
DRY_RUN: bool = os.getenv("DRY_RUN", "true").lower() not in ("false", "0", "no")

# Directory scanned for incoming price-list files.
PRICE_DIR: str = os.getenv("PRICE_DIR", "./sample_data")

# --- Domain knowledge: series and color aliases ---
# Map supplier series labels (as they appear in the price-list) to canonical names.
# Extend this when a supplier uses abbreviations or alternate spellings.
SERIES_MAP: dict[str, str] = {
    "CL": "Classic",
    "PR": "Premium",
    "ST": "Standard",
    "Classic": "Classic",
    "Premium": "Premium",
    "Standard": "Standard",
}

# Canonical color list.  Matcher normalises supplier color strings against this.
COLORS: list[str] = ["Red", "Brown", "Graphite", "Green", "Black", "Blue"]
