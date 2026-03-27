"""
Load BTC candles CSV, engineer features, target, chronological 80/10/10 split.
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


def load_raw_csv(path: Optional[Path] = None) -> pd.DataFrame:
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
    return df


def load_train_val_test(
    csv_path: Optional[Path] = None,
    train_frac: float = 0.8,
    val_frac: float = 0.1,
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
    Returns X_train, y_train, X_val, y_val, X_test, y_test, feature_cols.
    Target: target_close_ret = (next_close / current_close - 1) * 100
    """
    df = load_raw_csv(csv_path)
    c = df["close"]
    target = (c.shift(-1) / c - 1.0) * 100.0

    X_all, feature_cols = engineer_features(df)
    valid = target.notna() & np.isfinite(target)
    for col in feature_cols:
        valid &= X_all[col].notna() & np.isfinite(X_all[col])
    X_all = X_all.loc[valid]
    y_all = target.loc[valid].values.astype(np.float64)

    n = len(X_all)
    if n < 100:
        raise ValueError(f"Too few rows after cleaning: {n}")

    n_train = int(n * train_frac)
    n_val = int(n * val_frac)
    n_test = n - n_train - n_val
    if n_test < 1:
        raise ValueError("Split leaves empty test set; adjust fractions.")

    X_train = X_all.iloc[:n_train]
    y_train = y_all[:n_train]
    X_val = X_all.iloc[n_train : n_train + n_val]
    y_val = y_all[n_train : n_train + n_val]
    X_test = X_all.iloc[n_train + n_val :]
    y_test = y_all[n_train + n_val :]

    return X_train, y_train, X_val, y_val, X_test, y_test, feature_cols


def exponential_sample_weights(n_rows: int, half_life_hours: float) -> np.ndarray:
    """Recent rows get higher weight. Last row weight 1."""
    if n_rows < 2:
        return np.ones(n_rows, dtype=np.float64)
    lam = np.log(2.0) / half_life_hours
    t = np.arange(n_rows, dtype=np.float64)
    w = np.exp(lam * (t - (n_rows - 1)))
    w /= w.mean()
    return w.astype(np.float64)
