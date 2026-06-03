"""
Merge DOT daily candles (from Kraken resample) with macro CSVs in data/raw/.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from _io_util import project_root, raw_dir


def _to_date(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, utc=True, errors="coerce").dt.normalize()


def _fred_series(path: Path, name: str) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(path)
    df = pd.read_csv(path)
    df["date"] = _to_date(df["date"])
    df[name] = pd.to_numeric(df["value"].replace(".", np.nan), errors="coerce")
    return df[["date", name]].dropna(subset=["date"]).sort_values("date").drop_duplicates("date", keep="last")


def _yf(path: Path, name: str) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(path)
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = df.columns.get_level_values(0)
    idx = pd.to_datetime(df.index, utc=True).normalize()
    vc = "Adj Close" if "Adj Close" in df.columns else "Close"
    out = pd.DataFrame({"date": idx, name: pd.to_numeric(df[vc], errors="coerce")})
    return out.dropna(subset=["date"]).sort_values("date").drop_duplicates("date", keep="last")


def _fg(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(path)
    df = pd.read_csv(path)
    df["date"] = _to_date(df["date_utc"])
    df["fear_greed"] = pd.to_numeric(df["value"], errors="coerce")
    return df[["date", "fear_greed"]].dropna(subset=["date"]).sort_values("date").drop_duplicates("date", keep="last")


def run() -> Path:
    root = project_root()
    raw = raw_dir()
    dot_path = root / "data" / "dot_daily_candles.csv"
    if not dot_path.is_file():
        raise FileNotFoundError(
            f"Missing {dot_path}. Run: python src/build_daily_candles.py"
        )

    dot = pd.read_csv(dot_path)
    dot["date"] = _to_date(dot["date"])
    for c in ("open", "high", "low", "close", "volume"):
        dot[c] = pd.to_numeric(dot[c], errors="coerce")
    dot = dot.sort_values("date").drop_duplicates("date", keep="last")

    dot["dot_daily_return"] = (dot["close"] / dot["close"].shift(1) - 1.0) * 100.0

    m = dot.copy()
    m = m.merge(_fred_series(raw / "fred_DTWEXBGS.csv", "dxy"), on="date", how="left")
    m = m.merge(_fred_series(raw / "fred_DFF.csv", "fed_funds"), on="date", how="left")
    m = m.merge(_fred_series(raw / "fred_DGS10.csv", "y10"), on="date", how="left")
    m = m.merge(_fred_series(raw / "fred_CPIAUCSL.csv", "cpi"), on="date", how="left")
    m = m.merge(_yf(raw / "yfinance_GSPC.csv", "spx"), on="date", how="left")
    m = m.merge(_yf(raw / "yfinance_VIX.csv", "vix"), on="date", how="left")
    m = m.merge(_yf(raw / "yfinance_GC_F.csv", "gold"), on="date", how="left")
    m = m.merge(_fg(raw / "fear_greed_index.csv"), on="date", how="left")

    macro_cols = [
        c
        for c in m.columns
        if c not in ("date", "open", "high", "low", "close", "volume", "dot_daily_return")
    ]
    m[macro_cols] = m[macro_cols].ffill()

    out = root / "data" / "dot_daily_with_macro.csv"
    m.to_csv(out, index=False)

    print(f"Saved {out} shape={m.shape}")
    print("columns:", list(m.columns))
    print("null counts:\n", m.isna().sum().to_string())
    print(f"date range: {m['date'].min()} -> {m['date'].max()}")
    for c in m.columns:
        if c == "date":
            continue
        pct = 100.0 * float(m[c].notna().mean())
        print(f"  {c}: coverage {pct:.1f}%")
    return out


if __name__ == "__main__":
    run()
