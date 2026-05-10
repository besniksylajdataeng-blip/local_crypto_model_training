"""4h OHLCV resample — production parity with btc-model/src/data_loader.py."""
from __future__ import annotations

import pandas as pd


def resample_ohlcv_to_4h(df_1h: pd.DataFrame) -> pd.DataFrame:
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
    return (
        df.resample("4h", label="right", closed="right", origin="start_day")
        .agg(agg)
        .dropna(subset=["open", "high", "low", "close"])
    )
