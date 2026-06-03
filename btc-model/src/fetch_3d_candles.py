"""
Build 3-day (72h) OHLCV from the same Kraken 1h CSV as train_asset.py:
1h -> 4h (data_loader) -> 72h buckets (18 x 4h per 3D bar).

Saves a headered CSV: date, open, high, low, close, volume
(~654 rows for DOT on full history — ~11765/18).

  cd btc-model
  python src/fetch_3d_candles.py
  python src/fetch_3d_candles.py --csv-1h ../Kraken_OHLCVT/master_q4/DOTUSD_60.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from data_loader import resample_ohlcv_to_4h

# Same as train_asset: src/ -> btc-model
PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent


def _load_headerless_1h(csv_path: Path, asset_label: str) -> pd.DataFrame:
    names = ["date", "open", "high", "low", "close", "volume", "trades"]
    raw = pd.read_csv(csv_path, header=None, names=names, low_memory=False)
    raw["date"] = pd.to_datetime(raw["date"], unit="s", utc=True, errors="coerce")
    raw = raw.dropna(subset=["date"]).sort_values("date").set_index("date")
    for c in ("open", "high", "low", "close", "volume"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw = raw.dropna(subset=["open", "high", "low", "close", "volume"])
    print(
        f"{asset_label} 1h: {len(raw)} | [{raw.index.min()}] - [{raw.index.max()}]", flush=True
    )
    raw["volume_btc"] = raw["volume"]
    raw["volume_usdt"] = raw["close"] * raw["volume"]
    return raw.drop(columns=["volume", "trades"], errors="ignore")


def resample_4h_to_72h(df4: pd.DataFrame) -> pd.DataFrame:
    """Bucket 4h bars into 72h (3 calendar days of wall time; 18 four-hour bars)."""
    df = df4.sort_index()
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
        df.resample("72h", label="right", closed="right", origin="start_day")
        .agg(agg)
        .dropna(subset=["open", "high", "low", "close"])
    )
    return out


def _default_1h_paths() -> list[Path]:
    return [
        REPO_ROOT / "Kraken_OHLCVT" / "master_q4" / "DOTUSD_60.csv",
        REPO_ROOT / "data" / "DOTUSD_60.csv",
        PROJECT_ROOT / "data" / "DOTUSD_60.csv",
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default=str(PROJECT_ROOT / "data" / "dot_3d_candles.csv"),
    )
    parser.add_argument(
        "--csv-1h",
        type=str,
        default="",
        help="Headerless Kraken 1h OHLCV (e.g. DOTUSD_60.csv)",
    )
    parser.add_argument("--asset", type=str, default="DOT")
    args = parser.parse_args()
    out = Path(args.output)
    if not out.is_absolute():
        out = PROJECT_ROOT / out

    label = args.asset.strip().upper()
    c1h = Path(args.csv_1h) if str(args.csv_1h).strip() else None
    if c1h and not c1h.is_absolute():
        c1h = REPO_ROOT / c1h
    if c1h is None or not c1h.is_file():
        c1h = next((p for p in _default_1h_paths() if p.is_file()), None)
    if c1h is None:
        raise SystemExit(
            "No 1h CSV found. Pass --csv-1h to DOTUSD_60.csv (or equivalent)."
        )
    d1 = _load_headerless_1h(c1h, label)
    d4 = resample_ohlcv_to_4h(d1)
    print(
        f"{label} 4h: {len(d4)} | [{d4.index.min()}] - [{d4.index.max()}]", flush=True
    )
    d72 = resample_4h_to_72h(d4)
    print(
        f"{label} 72h (3D): {len(d72)} | [{d72.index.min()}] - [{d72.index.max()}]", flush=True
    )

    exp = d72.reset_index()
    if exp.columns[0] != "date":
        exp = exp.rename(columns={exp.columns[0]: "date"})
    vol = exp["volume_btc"] if "volume_btc" in exp.columns else exp.get("volume")
    export = pd.DataFrame(
        {
            "date": pd.to_datetime(exp["date"], utc=True).dt.strftime(
                "%Y-%m-%dT%H:%M:%S%z"
            ),
            "open": exp["open"],
            "high": exp["high"],
            "low": exp["low"],
            "close": exp["close"],
            "volume": vol,
        }
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    export.to_csv(out, index=False)
    print(f"Wrote {out} ({len(export)} rows)", flush=True)


if __name__ == "__main__":
    main()
