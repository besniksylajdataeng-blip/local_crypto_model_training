"""Load trailing rows from headerless Kraken *_60.csv (unix ts, OHLCV, trades)."""
from __future__ import annotations

import csv
from collections import deque
from pathlib import Path

import pandas as pd


def tail_headerless_kraken_60(csv_path: Path, *, max_rows: int = 12000) -> pd.DataFrame:
    dq: deque[list[str]] = deque(maxlen=max_rows)
    with csv_path.open(newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            dq.append(row)
    if not dq:
        return pd.DataFrame()

    raw = pd.DataFrame(list(dq), dtype=str)
    raw.columns = ["date", "open", "high", "low", "close", "volume", "trades"][: raw.shape[1]]
    raw["date"] = pd.to_numeric(raw["date"], errors="coerce")
    raw["date"] = pd.to_datetime(raw["date"], unit="s", utc=True, errors="coerce")
    for c in ("open", "high", "low", "close", "volume"):
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw = raw.dropna(subset=["date", "open", "high", "low", "close", "volume"]).sort_values("date")
    raw = raw.set_index("date")
    raw["volume_btc"] = raw["volume"]
    raw["volume_usdt"] = raw["close"] * raw["volume"]
    return raw[["open", "high", "low", "close", "volume_btc", "volume_usdt"]]
