"""
Engineer rolling / z-score macro + DOT features and next-day return target.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from _io_util import project_root

MACRO_COLS = ("dxy", "fed_funds", "y10", "cpi", "spx", "vix", "gold", "fear_greed")


def _z20(s: pd.Series) -> pd.Series:
    """Rolling z-score; flat windows (std ~ 0) map to 0 so rows are not dropped as NaN."""
    m = s.rolling(20, min_periods=20).mean()
    sd = s.rolling(20, min_periods=20).std()
    diff = s - m
    z = diff / sd
    zero_var = sd.notna() & (sd.abs() < 1e-12)
    return z.mask(zero_var, 0.0)


def _add_block(df: pd.DataFrame, col: str, prefix: str) -> pd.DataFrame:
    x = pd.to_numeric(df[col], errors="coerce")
    df[f"{prefix}_lvl"] = x
    df[f"{prefix}_pct1d"] = x.pct_change() * 100.0
    df[f"{prefix}_ma5"] = x.rolling(5, min_periods=5).mean()
    df[f"{prefix}_std5"] = x.rolling(5, min_periods=5).std()
    df[f"{prefix}_ma20"] = x.rolling(20, min_periods=20).mean()
    df[f"{prefix}_z20"] = _z20(x)
    return df


def run() -> Path:
    root = project_root()
    inp = root / "data" / "dot_daily_with_macro.csv"
    if not inp.is_file():
        raise FileNotFoundError(f"Missing {inp}. Run: python src/align_macro_features.py")

    df = pd.read_csv(inp)
    df["date"] = pd.to_datetime(df["date"], utc=True).dt.normalize()
    df = df.sort_values("date").reset_index(drop=True)

    close = pd.to_numeric(df["close"], errors="coerce")
    vol = pd.to_numeric(df["volume"], errors="coerce")

    for c in MACRO_COLS:
        if c not in df.columns:
            raise KeyError(f"Expected column {c} in {inp}")
        df = _add_block(df, c, c)

    df = _add_block(df.assign(_close=close), "_close", "dot_close")
    df = df.drop(columns=["_close"], errors="ignore")

    df["dot_daily_return"] = close.pct_change() * 100.0
    df["dot_mom5"] = (close / close.shift(5) - 1.0) * 100.0
    df["dot_mom10"] = (close / close.shift(10) - 1.0) * 100.0
    df["dot_mom20"] = (close / close.shift(20) - 1.0) * 100.0
    dr = df["dot_daily_return"]
    df["dot_ret_vol5"] = dr.rolling(5, min_periods=5).std()
    df["dot_ret_vol20"] = dr.rolling(20, min_periods=20).std()
    df["dot_vol_ratio"] = vol / vol.rolling(20, min_periods=20).mean()

    df["next_day_return"] = (close.shift(-1) / close - 1.0) * 100.0

    df = df.drop(columns=[c for c in MACRO_COLS if c in df.columns])

    # dot_close_pct1d duplicates dot_daily_return; keep the explicit return column only
    if "dot_close_pct1d" in df.columns:
        df = df.drop(columns=["dot_close_pct1d"])

    feat_drop = ["open", "high", "low", "close", "volume"]
    df = df.drop(columns=[c for c in feat_drop if c in df.columns], errors="ignore")

    before = len(df)
    df = df.dropna().reset_index(drop=True)
    after = len(df)

    out = root / "data" / "dot_1d_macro_features.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)

    feat_cols = [c for c in df.columns if c not in ("date", "next_day_return")]
    print(f"Saved {out}")
    print(f"total_features={len(feat_cols)} usable_rows={after} (dropped {before - after} rows with NaN)")
    print(f"date_range={df['date'].min()} -> {df['date'].max()}")
    return out


if __name__ == "__main__":
    run()
