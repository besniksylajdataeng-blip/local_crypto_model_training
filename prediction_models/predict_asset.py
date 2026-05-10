"""Shared predict logic — load config, Kraken→4h→75 feats→XGB→Supabase."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import Booster, DMatrix

_PKG = Path(__file__).resolve().parent
if str(_PKG) not in sys.path:
    sys.path.insert(0, str(_PKG))

from csv_ohlc import tail_headerless_kraken_60
from data_loader import resample_ohlcv_to_4h
from features import engineer_features
from kraken_io import fetch_kraken_ohlc_1h
from runtime_env import load_asset_config, supabase_client


def _candles_from_supabase(sb, table: str, *, limit: int = 15000) -> pd.DataFrame | None:
    try:
        q = (
            sb.table(table)
            .select("time_unix,open,high,low,close,volume")
            .order("time_unix", desc=True)
            .limit(limit)
            .execute()
        )
        rows = q.data or []
    except Exception:
        return None
    if not rows:
        return None
    cdf = pd.DataFrame(rows)
    cdf["timestamp"] = pd.to_datetime(cdf["time_unix"], unit="s", utc=True)
    cdf = cdf.sort_values("timestamp").set_index("timestamp")
    for col in ("open", "high", "low", "close", "volume"):
        cdf[col] = pd.to_numeric(cdf[col], errors="coerce")
    cdf["volume_btc"] = cdf["volume"]
    cdf["volume_usdt"] = cdf["close"] * cdf["volume"]
    return cdf[["open", "high", "low", "close", "volume_btc", "volume_usdt"]].dropna()


def model_booster(model_json: Path) -> Booster:
    if not model_json.is_file():
        raise FileNotFoundError(model_json)
    b = Booster()
    b.load_model(str(model_json))
    return b


def predict_latest(asset_slug: str, *, dry_run: bool) -> int:
    slug = asset_slug.strip().lower()
    cfg = load_asset_config(slug)
    pair = cfg["kraken_pair"].strip().upper()
    threshold = float(cfg["threshold_pct"])
    tbl_pred = cfg["supabase_table_predictions"]
    tbl_candles = cfg["supabase_table_candles"]
    model_relpath = cfg["model_path"].strip("/").replace("\\", "/")
    model_path = _PKG / "models" / slug / model_relpath
    variant = cfg.get("model_variant", "q50_lowreg")
    model_run_id = f"{slug}_{variant}"

    csv_path = _PKG.parent / "Kraken_OHLCVT" / "master_q4" / f"{pair}_60.csv"
    parts: list[pd.DataFrame] = []
    if csv_path.is_file():
        parts.append(tail_headerless_kraken_60(csv_path, max_rows=12000))
    parts.append(fetch_kraken_ohlc_1h(pair, limit=720))

    df1 = pd.concat(parts).sort_index()
    df1 = df1[~df1.index.duplicated(keep="last")]

    if not dry_run:
        try:
            sb_hist = supabase_client()
            hist = _candles_from_supabase(sb_hist, tbl_candles)
            if hist is not None and len(hist) > 100:
                df1 = pd.concat([hist, df1]).sort_index()
                df1 = df1[~df1.index.duplicated(keep="last")]
        except SystemExit:
            pass
        except Exception:
            pass

    if df1.empty:
        print("No 1h candle history available.", file=sys.stderr)
        return 1

    df4 = resample_ohlcv_to_4h(df1)
    feats, fcols = engineer_features(df4, bar_hours=4)
    feats = feats.dropna()
    if feats.empty:
        print("No complete feature rows after NaN drop.", file=sys.stderr)
        return 1

    last_ts = feats.index[-1]
    x_row = feats.iloc[-1:][fcols].values.astype(np.float64)
    booster = model_booster(model_path)
    pred_pct = float(booster.predict(DMatrix(x_row, feature_names=fcols))[0])
    mag = abs(pred_pct)
    hc = mag >= threshold

    row = {
        "prediction_time": last_ts.isoformat(),
        "predicted_change_pct": pred_pct,
        "signal_magnitude_pct": mag,
        "is_high_conviction": hc,
        "model_run_id": model_run_id,
    }

    print(json.dumps(row, indent=2))
    print(f"threshold_pct={threshold} high_conviction={hc}")

    if dry_run:
        print("(dry-run) skipping Supabase upsert")
        return 0

    sb = supabase_client()
    sb.table(tbl_pred).upsert(row).execute()
    print(f"Upserted → {tbl_pred}")
    return 0


def main(asset_slug: str) -> int:
    dry = "--dry-run" in sys.argv
    return predict_latest(asset_slug, dry_run=dry)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("asset", nargs="?", default="fil")
    ap.add_argument("--dry-run", action="store_true")
    ns = ap.parse_args()
    raise SystemExit(predict_latest(ns.asset, dry_run=ns.dry_run))
