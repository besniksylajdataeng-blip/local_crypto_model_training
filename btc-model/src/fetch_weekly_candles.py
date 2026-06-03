"""
Fetch DOT/USD (or other assets) weekly OHLCV for weekly-bar experiments.

1) Tries Kraken public OHLC: interval=10080 (minutes in 7 days).
2) If that fails or returns too few bars, aggregates from a Kraken 1h CSV (same
   headerless format as train_asset.py) by resampling 1h -> 4h -> weekly.

Usage (from repo root or btc-model):

  python src/fetch_weekly_candles.py
  python src/fetch_weekly_candles.py --source 4h --csv-4h ../Kraken_OHLCVT/master_q4/DOTUSD_60.csv
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from data_loader import resample_ohlcv_to_4h

# Same as train_asset.py: this file lives in src/, so parents[1] is btc-model/
PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent

KRAKEN_OHLC = "https://api.kraken.com/0/public/OHLC"
MIN_BARS = 50


def _resample_to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    """df: datetime index, open/high/low/close, volume_btc, volume_usdt (as in 4h pipeline)."""
    df = df.sort_index()
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    else:
        df.index = df.index.tz_convert("UTC")
    agg = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume_btc": "sum",
        "volume_usdt": "sum",
    }
    out = (
        df.resample("W", label="right", closed="right", origin="start_day")
        .agg(agg)
        .dropna(subset=["open", "high", "low", "close"])
    )
    return out


def _load_headerless_1h(csv_path: Path, asset_label: str) -> pd.DataFrame:
    names = ["date", "open", "high", "low", "close", "volume", "trades"]
    raw = pd.read_csv(csv_path, header=None, names=names, low_memory=False)
    raw["date"] = pd.to_datetime(raw["date"], unit="s", utc=True, errors="coerce")
    raw = raw.dropna(subset=["date"]).sort_values("date").set_index("date")
    for c in ("open", "high", "low", "close", "volume"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw = raw.dropna(subset=["open", "high", "low", "close", "volume"])
    print(f"{asset_label} 1h bars: {len(raw)} | [{raw.index.min()}] - [{raw.index.max()}]", flush=True)
    raw["volume_btc"] = raw["volume"]
    raw["volume_usdt"] = raw["close"] * raw["volume"]
    return raw.drop(columns=["volume", "trades"], errors="ignore")


def _ohlcv_from_4h_csv(path: Path, asset_label: str) -> pd.DataFrame:
    d1 = _load_headerless_1h(path, asset_label)
    d4 = resample_ohlcv_to_4h(d1)
    print(
        f"{asset_label} 4h after resample: {len(d4)} | [{d4.index.min()}] - [{d4.index.max()}]",
        flush=True,
    )
    w = _resample_to_weekly(d4)
    return w


def _parse_kraken_ohlc(payload: Dict[str, Any], pair_hint: Optional[str] = None) -> List[List[Any]]:
    err = payload.get("error") or []
    if err:
        raise RuntimeError(f"Kraken error: {err}")
    result = payload.get("result") or {}
    if not isinstance(result, dict):
        return []
    # "last" key holds last id; the pair key is the first non-last key
    for k, v in result.items():
        if k == "last":
            continue
        if isinstance(v, list):
            return v
    for k, v in result.items():
        if k != "last" and isinstance(v, list):
            return v
    return []


def _kraken_rows_to_dataframe(rows: List[List[Any]]) -> pd.DataFrame:
    # time, o, h, l, c, vwap, vol, count
    rec = []
    for r in rows:
        if not r or len(r) < 7:
            continue
        t = int(float(r[0]))
        o, h, l, c = (float(x) for x in r[1:5])
        vol = float(r[6])
        rec.append(
            {
                "date": pd.Timestamp(t, unit="s", tz="UTC"),
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "volume": vol,
            }
        )
    if not rec:
        return pd.DataFrame()
    df = pd.DataFrame(rec).set_index("date").sort_index()
    df["volume_btc"] = df["volume"]
    df["volume_usdt"] = df["close"] * df["volume"]
    return df.drop(columns=["volume"])


def fetch_kraken_weekly(pair: str, interval: int = 10080) -> pd.DataFrame:
    """
    `pair` like DOTUSD (Kraken normalizes; response key may differ).
    """
    q = urllib.parse.urlencode({"pair": pair, "interval": str(interval)})
    url = f"{KRAKEN_OHLC}?{q}"
    req = urllib.request.Request(url, headers={"User-Agent": "local-model-training/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw_rows = _parse_kraken_ohlc(data)
    if not raw_rows:
        raise RuntimeError("Kraken returned no OHLC rows")
    df1 = _kraken_rows_to_dataframe(raw_rows)
    n = len(df1)
    print(
        f"Kraken OHLC: {n} {interval}m bars | [{df1.index.min()}] - [{df1.index.max()}]",
        flush=True,
    )
    # interval=10080: one bar per 7d — no second resample
    if interval == 10080:
        return df1
    return _resample_to_weekly(df1)


def _weekly_to_output_csv(df: pd.DataFrame, out_path: Path) -> None:
    out = df.copy()
    out = out.reset_index()
    if "date" not in out.columns and out.columns[0] != "date":
        out = out.rename(columns={out.columns[0]: "date"})
    for c in ("date", "open", "high", "low", "close"):
        if c not in out.columns:
            raise ValueError(f"Missing {c} in output frame")
    vol = out["volume_btc"] if "volume_btc" in out.columns else out.get("volume", pd.Series(dtype=float))
    if isinstance(vol, pd.DataFrame):
        vol = vol.iloc[:, 0]
    export = pd.DataFrame(
        {
            "date": out["date"].dt.tz_convert("UTC").dt.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "open": out["open"],
            "high": out["high"],
            "low": out["low"],
            "close": out["close"],
            "volume": vol,
        }
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    export.to_csv(out_path, index=False)
    print(f"Wrote {out_path} ({len(export)} rows)", flush=True)


def _default_4h_paths() -> List[Path]:
    return [
        REPO_ROOT / "Kraken_OHLCVT" / "master_q4" / "DOTUSD_60.csv",
        REPO_ROOT / "data" / "DOTUSD_60.csv",
        PROJECT_ROOT / "data" / "DOTUSD_60.csv",
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build weekly OHLCV CSV (Kraken or from 1h/4h pipeline).")
    parser.add_argument(
        "--output",
        type=str,
        default=str(PROJECT_ROOT / "data" / "dot_weekly_candles.csv"),
        help="Output path (default: btc-model/data/dot_weekly_candles.csv)",
    )
    parser.add_argument(
        "--pair", type=str, default="DOTUSD", help="Kraken pair (OHLC) or prefix for 4h file discovery"
    )
    parser.add_argument(
        "--source",
        type=str,
        choices=("auto", "kraken", "4h"),
        default="auto",
    )
    parser.add_argument(
        "--csv-4h",
        type=str,
        default="",
        help="Explicit path to headerless 1h Kraken CSV (same as train_asset); 4h+weekly derived from it",
    )
    args = parser.parse_args()
    out_path = Path(args.output)
    if not out_path.is_absolute():
        out_path = PROJECT_ROOT / out_path

    pair = args.pair.strip().upper()
    df: Optional[pd.DataFrame] = None

    if args.source in ("auto", "kraken"):
        try:
            d_raw = fetch_kraken_weekly(pair, interval=10080)
            # Kraken 10080 returns one row per week already; ensure W alignment
            if len(d_raw) < MIN_BARS and args.source == "auto":
                raise RuntimeError("too_few_bars")
            df = d_raw
        except Exception as e:
            print(f"Kraken weekly fetch not used ({e}); falling back to 4h aggregation if available.", flush=True)
            if args.source == "kraken":
                raise

    if df is None or len(df) < MIN_BARS:
        c4 = Path(args.csv_4h) if str(args.csv_4h).strip() else None
        if c4 and not c4.is_absolute():
            c4 = REPO_ROOT / c4
        if c4 and c4.is_file():
            path = c4
        else:
            path = next((p for p in _default_4h_paths() if p.is_file()), None)
            if path is None:
                print(
                    "No 4h/1h CSV found. Set --csv-4h to headerless Kraken 1h file (e.g. DOTUSD_60.csv).",
                    flush=True,
                )
                raise SystemExit(1)
        print(f"Using 4h/weekly aggregation from: {path}", flush=True)
        df = _ohlcv_from_4h_csv(path, pair)
        if len(df) < MIN_BARS:
            print(f"WARNING: only {len(df)} weekly bars (expected ~280 for DOT on long history).", flush=True)

    _weekly_to_output_csv(df, out_path)
    u0, u1 = df.index.min(), df.index.max()
    print(f"Weekly bars: {len(df)} | [{u0}] - [{u1}]", flush=True)


if __name__ == "__main__":
    main()
