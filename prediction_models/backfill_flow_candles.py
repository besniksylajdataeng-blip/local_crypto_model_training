"""Kraken 1h OHLC → FLOW_candles_1hr (Supabase backfill)."""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backfill_asset import main

if __name__ == "__main__":
    raise SystemExit(main("FLOW"))
