"""Fill actual closes / errors on predictions once next 4h bar exists."""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_PKG = Path(__file__).resolve().parent
if str(_PKG) not in sys.path:
    sys.path.insert(0, str(_PKG))

from data_loader import resample_ohlcv_to_4h
from runtime_env import load_asset_config, supabase_client


def _sign(x: float) -> int:
    return 1 if x > 0 else (-1 if x < 0 else 0)


def main(asset_slug: str) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--limit-rows", type=int, default=200)
    args, _ = p.parse_known_args()

    slug = asset_slug.strip().lower()
    cfg = load_asset_config(slug)
    tbl_pred = cfg["supabase_table_predictions"]
    tbl_candles = cfg["supabase_table_candles"]

    sb = supabase_client()

    pending = (
        sb.table(tbl_pred)
        .select("id,prediction_time,predicted_change_pct")
        .is_("actual_close", None)
        .order("prediction_time", desc=False)
        .limit(args.limit_rows)
        .execute()
    )
    data = pending.data or []
    if not data:
        print("No predictions pending enrichment.")
        return 0

    candles = (
        sb.table(tbl_candles)
        .select("time_unix,open,high,low,close,volume")
        .order("time_unix", desc=False)
        .limit(50000)
        .execute()
    )
    cdat = candles.data or []
    if not cdat:
        print("No candles in Supabase; run backfill first.", file=sys.stderr)
        return 1

    cdf = pd.DataFrame(cdat)
    cdf["timestamp"] = pd.to_datetime(cdf["time_unix"], unit="s", utc=True)
    cdf = cdf.sort_values("timestamp").set_index("timestamp")
    for col in ("open", "high", "low", "close", "volume"):
        cdf[col] = pd.to_numeric(cdf[col], errors="coerce")
    cdf["volume_btc"] = cdf["volume"]
    cdf["volume_usdt"] = cdf["close"] * cdf["volume"]
    cdf = cdf[["open", "high", "low", "close", "volume_btc", "volume_usdt"]].dropna()

    df4 = resample_ohlcv_to_4h(cdf)

    updates = 0
    for row in data:
        pt = pd.to_datetime(row["prediction_time"], utc=True)
        if pt not in df4.index:
            continue
        idx = df4.index.get_loc(pt)
        if isinstance(idx, slice) or (isinstance(idx, np.ndarray) and idx.ndim > 0):
            continue
        base_i = int(idx)
        j = base_i + 1
        if j >= len(df4):
            continue

        entry_close = float(df4.iloc[base_i]["close"])
        actual_close = float(df4.iloc[j]["close"])
        pred_pct = float(row["predicted_change_pct"])
        predicted_close = entry_close * (1.0 + pred_pct / 100.0)
        actual_pct = (actual_close - entry_close) / entry_close * 100.0 if entry_close else math.nan
        err_pct = (
            (predicted_close - actual_close) / actual_close * 100.0 if actual_close else math.nan
        )
        direction_correct = _sign(pred_pct) == _sign(actual_pct)

        patch = {
            "actual_close": actual_close,
            "predicted_close": predicted_close,
            "prediction_error_pct": err_pct,
            "direction_correct": direction_correct,
        }
        print(f"id={row['id']} prediction_time={row['prediction_time']} actual_pct={actual_pct:.4f}")

        if args.dry_run:
            continue

        sb.table(tbl_pred).update(patch).eq("id", row["id"]).execute()
        updates += 1

    print(f"Updated {updates} row(s) in {tbl_pred}" + (" (dry-run)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "fil"))
