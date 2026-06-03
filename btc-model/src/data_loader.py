"""
Load BTC candles CSV, optional 4h resample, engineer features, chronological split.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config import INTERVAL_DEFAULT, bar_hours_for, normalize_interval
from features import engineer_features

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = PROJECT_ROOT / "data" / "btcusdt_history_1hr_candles.csv"


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    rename_map = {
        "volume_btc": "volume_btc",
        "volume_usdt": "volume_usdt",
        "volumebtc": "volume_btc",
        "volumeusdt": "volume_usdt",
    }
    for k, v in rename_map.items():
        if k in df.columns and v not in df.columns:
            df = df.rename(columns={k: v})
    return df


def resample_ohlcv_to_4h(df_1h: pd.DataFrame) -> pd.DataFrame:
    """
    Collapse 1h OHLCV to 4h bars aligned to UTC bucket ends
    00:00, 04:00, 08:00, 12:00, 16:00, 20:00 (label='right', closed='right').
    open=first, high=max, low=min, close=last, volumes=sum.
    """
    df = df_1h.sort_index().copy()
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
        df.resample("4h", label="right", closed="right", origin="start_day")
        .agg(agg)
        .dropna(subset=["open", "high", "low", "close"])
    )
    return out


def load_raw_csv(path: Optional[Path] = None, interval: str = INTERVAL_DEFAULT) -> pd.DataFrame:
    """
    Load 1h CSV from disk; if interval is 4h, resample in memory (no API).
    """
    csv_path = Path(path) if path else DEFAULT_CSV
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    df = pd.read_csv(csv_path)
    df = _normalize_columns(df)
    if "date" not in df.columns:
        raise ValueError("Expected a 'date' column")
    df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").set_index("date")
    needed = ["open", "high", "low", "close", "volume_btc", "volume_usdt"]
    df = df[[c for c in needed if c in df.columns]]
    for col in ("open", "high", "low", "close", "volume_btc", "volume_usdt"):
        if col not in df.columns:
            raise ValueError(f"Missing column {col} after normalize. Got: {list(df.columns)}")
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close"])

    iv = normalize_interval(interval)
    if iv == "4h":
        df = resample_ohlcv_to_4h(df)
    elif iv != "1h":
        raise ValueError(interval)
    return df


def load_train_val_test(
    csv_path: Optional[Path] = None,
    interval: str = INTERVAL_DEFAULT,
    test_frac: float = 0.2,
    val_frac_of_train: float = 0.125,
) -> Tuple[
    pd.DataFrame,
    np.ndarray,
    pd.DataFrame,
    np.ndarray,
    pd.DataFrame,
    np.ndarray,
    List[str],
]:
    """
    Chronological split: first (1-test_frac) of rows → train+val pool; last test_frac → test.
    From the train+val pool, last val_frac_of_train fraction → validation, rest → train.

    Target: next-bar close return in % — (next_close / close - 1) * 100 on the chosen interval.
    """
    iv = normalize_interval(interval)
    bh = bar_hours_for(iv)
    df = load_raw_csv(csv_path, interval=iv)
    c = df["close"]
    target = (c.shift(-1) / c - 1.0) * 100.0

    X_all, feature_cols = engineer_features(df, bar_hours=bh)
    valid = target.notna() & np.isfinite(target)
    for col in feature_cols:
        valid &= X_all[col].notna() & np.isfinite(X_all[col])
    X_all = X_all.loc[valid]
    y_all = target.loc[valid].values.astype(np.float64)

    n = len(X_all)
    if n < 100:
        raise ValueError(f"Too few rows after cleaning: {n}")

    n_test = max(1, int(n * test_frac))
    train_pool_end = n - n_test
    if train_pool_end < 50:
        raise ValueError("Train+val pool too small; reduce test_frac.")

    n_val = max(50, int(train_pool_end * val_frac_of_train))
    n_train = train_pool_end - n_val
    if n_train < 50:
        raise ValueError("Train split too small.")

    X_train = X_all.iloc[:n_train]
    y_train = y_all[:n_train]
    X_val = X_all.iloc[n_train:train_pool_end]
    y_val = y_all[n_train:train_pool_end]
    X_test = X_all.iloc[train_pool_end:]
    y_test = y_all[train_pool_end:]

    return X_train, y_train, X_val, y_val, X_test, y_test, feature_cols


def exponential_sample_weights(
    n_rows: int,
    half_life_hours: float,
    bar_hours: int = 1,
) -> np.ndarray:
    """Recent rows get higher weight; half-life in wall-clock hours → converted to row counts."""
    if n_rows < 2:
        return np.ones(n_rows, dtype=np.float64)
    half_life_rows = max(1.0, half_life_hours / float(bar_hours))
    lam = np.log(2.0) / half_life_rows
    t = np.arange(n_rows, dtype=np.float64)
    w = np.exp(lam * (t - (n_rows - 1)))
    w /= w.mean()
    return w.astype(np.float64)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Load local 1h CSV; optional resample to 4h (no API).")
    ap.add_argument("--interval", type=str, default=INTERVAL_DEFAULT, help="1h or 4h")
    ap.add_argument("--csv", type=str, default=None, help="Path to CSV (default: data/btcusdt_history_1hr_candles.csv)")
    ns = ap.parse_args()
    p = Path(ns.csv) if ns.csv else None
    d = load_raw_csv(p, interval=ns.interval)
    print(f"interval={normalize_interval(ns.interval)} rows={len(d)} range={d.index.min()} .. {d.index.max()}")
