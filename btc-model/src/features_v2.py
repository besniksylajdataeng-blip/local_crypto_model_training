"""
Enhanced features: base 75 from `features.engineer_features`, optional funding/OI, optional SHAP drops.

New files only — does not change features.py.

  from features_v2 import engineer_features_v2
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from features import engineer_features

NEW_FUNDING_COLS = [
    "funding_rate_latest",
    "funding_rate_ma_24h",
    "funding_rate_ma_72h",
    "funding_rate_zscore",
    "funding_rate_cumulative_24h",
    "funding_rate_direction",
]
NEW_OI_COLS = [
    "oi_current",
    "oi_change_pct_4h",
    "oi_change_pct_24h",
    "oi_ma_ratio",
    "oi_zscore_30d",
    "oi_price_divergence",
]


def _read_shap_drop_set(shap_csv: Optional[Path], drop_bottom: int) -> set:
    if shap_csv is None or drop_bottom <= 0:
        return set()
    p = Path(shap_csv)
    if not p.is_file():
        return set()
    rnk = pd.read_csv(p)
    if "feature" not in rnk.columns:
        return set()
    col = "mean_abs_shap" if "mean_abs_shap" in rnk.columns else rnk.columns[1]
    rnk = rnk.sort_values(col, ascending=True)
    bottom = rnk.head(drop_bottom)["feature"].astype(str).tolist()
    return set(bottom)


def _prepare_funding_features(funding_df: pd.DataFrame) -> pd.DataFrame:
    """One row per funding timestamp (8h) with derived columns."""
    f = funding_df.copy()
    if "timestamp" not in f.columns or "funding_rate" not in f.columns:
        raise ValueError("funding_df needs columns: timestamp, funding_rate")
    f["timestamp"] = pd.to_datetime(f["timestamp"], utc=True, errors="coerce")
    f = f.dropna(subset=["timestamp"])
    f = f.sort_values("timestamp").drop_duplicates(subset=["timestamp"])
    fr = pd.to_numeric(f["funding_rate"], errors="coerce")
    f["funding_rate_latest"] = fr
    f["funding_rate_ma_24h"] = fr.rolling(3, min_periods=1).mean()
    f["funding_rate_ma_72h"] = fr.rolling(9, min_periods=1).mean()
    roll90 = fr.rolling(90, min_periods=10)
    f["funding_rate_zscore"] = (fr - roll90.mean()) / roll90.std().replace(0, np.nan)
    f["funding_rate_cumulative_24h"] = fr.rolling(3, min_periods=1).sum()
    f["funding_rate_direction"] = np.sign(fr)
    out = f[
        ["timestamp"]
        + [c for c in NEW_FUNDING_COLS if c in f.columns]
    ].copy()
    return out.sort_values("timestamp")


def _asof_left_on_bars(
    bar_index: pd.DatetimeIndex,
    right: pd.DataFrame,
    right_time_col: str,
) -> pd.DataFrame:
    left = pd.DataFrame({"ts": bar_index})
    r = right.sort_values(right_time_col).copy()
    m = pd.merge_asof(
        left.sort_values("ts"),
        r.sort_values(right_time_col),
        left_on="ts",
        right_on=right_time_col,
        direction="backward",
    )
    return m.set_index("ts").reindex(bar_index)


def _add_oi_columns_to_frame(
    X: pd.DataFrame,
    oi_df: pd.DataFrame,
    price_close: pd.Series,
) -> None:
    """Mutates X in place: OI merged to bar index, then rolling stats on aligned series."""
    o = oi_df.copy()
    if "timestamp" not in o.columns or "open_interest" not in o.columns:
        raise ValueError("oi_df needs columns: timestamp, open_interest")
    o["timestamp"] = pd.to_datetime(o["timestamp"], utc=True, errors="coerce")
    o = o.dropna(subset=["timestamp"]).sort_values("timestamp").drop_duplicates(subset=["timestamp"])
    o["open_interest"] = pd.to_numeric(o["open_interest"], errors="coerce")
    m = _asof_left_on_bars(X.index, o[["timestamp", "open_interest"]], "timestamp")
    oi_s = pd.Series(m["open_interest"].values, index=X.index, dtype="float64")
    X["oi_current"] = oi_s.values
    X["oi_change_pct_4h"] = oi_s.pct_change().mul(100.0).values
    X["oi_change_pct_24h"] = oi_s.pct_change(6).mul(100.0).values
    ma7 = oi_s.rolling(42, min_periods=5).mean()
    X["oi_ma_ratio"] = (oi_s / ma7.replace(0, np.nan)).values
    roll180 = oi_s.rolling(180, min_periods=20)
    X["oi_zscore_30d"] = ((oi_s - roll180.mean()) / roll180.std().replace(0, np.nan)).values
    pc = price_close.reindex(X.index).ffill()
    price_pct = pc.pct_change().mul(100.0)
    div = oi_s.pct_change().mul(100.0) - price_pct
    X["oi_price_divergence"] = div.values


def engineer_features_v2(
    df_all: pd.DataFrame,
    bar_hours: int = 4,
    funding_df: Optional[pd.DataFrame] = None,
    oi_df: Optional[pd.DataFrame] = None,
    shap_csv: Optional[Path] = None,
    drop_bottom: int = 20,
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Base 75 features from `engineer_features`, drop bottom-N from SHAP CSV if present,
    append funding/OI features when DataFrames provided.
    """
    X, base_cols = engineer_features(df_all, bar_hours=bar_hours)
    drop_set = _read_shap_drop_set(Path(shap_csv) if shap_csv else None, drop_bottom)
    drop_existing = [c for c in base_cols if c in drop_set]
    X = X.drop(columns=drop_existing, errors="ignore")

    idx = X.index
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    X.index = idx

    close = df_all["close"].copy()
    if close.index.tz is None:
        close.index = close.index.tz_localize("UTC")
    else:
        close.index = close.index.tz_convert("UTC")
    close = close.reindex(X.index)

    if funding_df is not None and len(funding_df) > 0:
        ff = _prepare_funding_features(funding_df)
        m = _asof_left_on_bars(X.index, ff, "timestamp")
        for c in NEW_FUNDING_COLS:
            if c in m.columns:
                X[c] = m[c].values
            else:
                X[c] = np.nan
    if oi_df is not None and len(oi_df) > 0:
        _add_oi_columns_to_frame(X, oi_df, close)

    # Missing history for funding/OI: ffill then 0 so rows aren't dropped by train loaders.
    for c in list(X.columns):
        if c in NEW_FUNDING_COLS or c in NEW_OI_COLS:
            X[c] = pd.to_numeric(X[c], errors="coerce").ffill().fillna(0.0)

    feature_cols = [c for c in X.columns]
    print(
        f"features_v2: total feature count = {len(feature_cols)} "
        f"(base {len(base_cols)}, dropped {len(drop_existing)}, new funding/OI as available)"
    )
    return X, feature_cols
