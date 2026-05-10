"""Cold/backfill 1h candles from Kraken → Supabase."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parent
if str(_PKG) not in sys.path:
    sys.path.insert(0, str(_PKG))

from kraken_io import fetch_kraken_ohlc_1h
from runtime_env import load_asset_config, supabase_client


def main(asset_slug: str) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--limit", type=int, default=721)
    args, _ = p.parse_known_args()

    slug = asset_slug.strip().lower()
    cfg = load_asset_config(slug)
    pair = cfg["kraken_pair"].strip().upper()
    tbl = cfg["supabase_table_candles"]

    df = fetch_kraken_ohlc_1h(pair, limit=args.limit)
    rows = []
    for ts, r in df.iterrows():
        u = int(ts.timestamp())
        rows.append(
            {
                "time_unix": u,
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
                "volume": float(r["volume_btc"]),
            }
        )

    print(f"{slug.upper()} {pair}: fetched {len(rows)} hourly candles → table {tbl}")
    if args.dry_run:
        print("(dry-run) skipping Supabase upsert")
        return 0

    sb = supabase_client()
    # Chunk upserts for reliability
    chunk = 400
    for i in range(0, len(rows), chunk):
        sb.table(tbl).upsert(rows[i : i + chunk]).execute()
    print("Upsert complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "fil"))
