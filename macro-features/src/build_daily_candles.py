"""
Resample Kraken 1h OHLCVT to daily candles (read-only path outside macro-features).

Output: macro-features/data/dot_daily_candles.csv
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from _io_util import project_root

# READ ONLY — do not copy or modify Kraken files (repo-relative default)
DEFAULT_KRAKEN_1H = (
    project_root().parent / "btc-model" / "Kraken_OHLCVT" / "master_q4" / "DOTUSD_60.csv"
)
COLS = ["time_unix", "open", "high", "low", "close", "volume", "trades"]


def _resolve_kraken_1h(cli_path: Path | None) -> Path:
    if cli_path is not None:
        return cli_path
    env = os.environ.get("KRAKEN_DOT_1H", "").strip()
    if env:
        return Path(env)
    if DEFAULT_KRAKEN_1H.is_file():
        return DEFAULT_KRAKEN_1H
    alt = project_root().parent / "Kraken_OHLCVT" / "master_q4" / "DOTUSD_60.csv"
    if alt.is_file():
        return alt
    raise FileNotFoundError(
        "Kraken 1h CSV not found. Tried:\n"
        f"  1) {DEFAULT_KRAKEN_1H}\n"
        f"  2) {alt}\n"
        "Pass path as argv[1] or set env KRAKEN_DOT_1H (read-only)."
    )


def build(kraken_path: Path | None = None) -> Path:
    kraken_path = _resolve_kraken_1h(kraken_path)
    if not kraken_path.is_file():
        raise FileNotFoundError(f"Kraken 1h CSV not found: {kraken_path}")

    df = pd.read_csv(kraken_path, header=None, names=COLS)
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["time_unix"] = pd.to_numeric(df["time_unix"], errors="coerce")

    # Kraken exports are usually seconds; if median timestamp looks like ms, adjust
    med = df["time_unix"].median()
    if med > 1e12:
        dt = pd.to_datetime(df["time_unix"], unit="ms", utc=True)
    else:
        dt = pd.to_datetime(df["time_unix"], unit="s", utc=True)

    df = df.set_index(dt).sort_index()
    daily = df.resample("1D").agg(
        {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        }
    )
    daily = daily.dropna(subset=["open", "high", "low", "close"], how="all")
    daily.index.name = "date"
    daily = daily.reset_index()
    daily["date"] = pd.to_datetime(daily["date"], utc=True).dt.normalize()

    out_dir = project_root() / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "dot_daily_candles.csv"
    daily[["date", "open", "high", "low", "close", "volume"]].to_csv(out_path, index=False)

    n = len(daily)
    print(f"Saved {out_path}")
    print(f"rows={n} date_range={daily['date'].min().date()} -> {daily['date'].max().date()}")
    print("first 5 rows:")
    print(daily.head().to_string(index=False))
    return out_path


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    build(p)
