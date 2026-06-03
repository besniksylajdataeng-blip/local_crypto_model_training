"""
N-hour OHLCV from the same Kraken 1h CSV as train_asset: 1h -> 4h -> Nh buckets.

  python src/fetch_nd_candles.py --hours 48   # -> data/dot_2d_candles.csv (~980 rows)
  python src/fetch_nd_candles.py --hours 24  # -> data/dot_1d_candles.csv (~1961 rows)
  python src/fetch_nd_candles.py --hours 72   # 3D (~654 rows, same as fetch_3d_candles)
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

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent

# Default data/ filenames per --hours
_DEFAULT_CSV: dict[int, str] = {
    24: "dot_1d_candles.csv",
    48: "dot_2d_candles.csv",
    72: "dot_3d_candles.csv",
}


def _load_headerless_1h(csv_path: Path, asset_label: str) -> pd.DataFrame:
    names = ["date", "open", "high", "low", "close", "volume", "trades"]
    raw = pd.read_csv(csv_path, header=None, names=names, low_memory=False)
    raw["date"] = pd.to_datetime(raw["date"], unit="s", utc=True, errors="coerce")
    raw = raw.dropna(subset=["date"]).sort_values("date").set_index("date")
    for c in ("open", "high", "low", "close", "volume"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw = raw.dropna(subset=["open", "high", "low", "close", "volume"])
    print(
        f"{asset_label} 1h: {len(raw)} | [{raw.index.min()}] - [{raw.index.max()}]",
        flush=True,
    )
    raw["volume_btc"] = raw["volume"]
    raw["volume_usdt"] = raw["close"] * raw["volume"]
    return raw.drop(columns=["volume", "trades"], errors="ignore")


def resample_4h_to_n_hours(df4: pd.DataFrame, hours: int) -> pd.DataFrame:
    if hours < 1 or hours % 4 != 0:
        raise SystemExit(
            f"--hours must be a multiple of 4 (aligned with 4h input); got {hours}"
        )
    rule = f"{int(hours)}h"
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
    return (
        df.resample(rule, label="right", closed="right", origin="start_day")
        .agg(agg)
        .dropna(subset=["open", "high", "low", "close"])
    )


def _default_1h_paths() -> list[Path]:
    return [
        REPO_ROOT / "Kraken_OHLCVT" / "master_q4" / "DOTUSD_60.csv",
        REPO_ROOT / "data" / "DOTUSD_60.csv",
        PROJECT_ROOT / "data" / "DOTUSD_60.csv",
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--hours",
        type=int,
        required=True,
        help="Bar length in hours (4,8,...,72). 24=1D, 48=2D, 72=3D of 4h groups.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="",
        help="Override output path (default: data/dot_<1d|2d|3d|...>_candles.csv by hours).",
    )
    parser.add_argument(
        "--csv-1h",
        type=str,
        default="",
        help="Headerless Kraken 1h OHLCV (e.g. DOTUSD_60.csv).",
    )
    parser.add_argument("--asset", type=str, default="DOT")
    args = parser.parse_args()
    h = int(args.hours)
    label = args.asset.strip().lower()

    if not args.output.strip():
        out_name = _DEFAULT_CSV.get(h, f"dot_{h}h_candles.csv")
        out = PROJECT_ROOT / "data" / out_name
    else:
        out = Path(args.output)
        if not out.is_absolute():
            out = PROJECT_ROOT / out

    c1h = Path(args.csv_1h) if str(args.csv_1h).strip() else None
    if c1h and not c1h.is_absolute():
        c1h = REPO_ROOT / c1h
    if c1h is None or not c1h.is_file():
        c1h = next((p for p in _default_1h_paths() if p.is_file()), None)
    if c1h is None:
        raise SystemExit("No 1h CSV; pass --csv-1h.")

    tag = {24: "1D", 48: "2D", 72: "3D"}.get(h, f"{h}h")
    d1 = _load_headerless_1h(c1h, label.upper())
    d4 = resample_ohlcv_to_4h(d1)
    print(
        f"{label.upper()} 4h: {len(d4)} | [{d4.index.min()}] - [{d4.index.max()}]",
        flush=True,
    )
    dn = resample_4h_to_n_hours(d4, h)
    print(
        f"{label.upper()} {h}h ({tag}): {len(dn)} | [{dn.index.min()}] - [{dn.index.max()}]",
        flush=True,
    )

    exp = dn.reset_index()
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
