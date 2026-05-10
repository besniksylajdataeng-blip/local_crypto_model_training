"""Kraken public OHLC → DataFrame (1h bars)."""
from __future__ import annotations

import json
import urllib.request
from typing import Any

import pandas as pd


def fetch_kraken_ohlc_1h(pair: str, *, limit: int = 721) -> pd.DataFrame:
    """Returns 1h candles with DatetimeIndex UTC. Columns: open, high, low, close, volume_btc, volume_usdt."""
    pair = pair.strip().upper()
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=60"
    if limit:
        url += f"&count={int(limit)}"

    req = urllib.request.Request(url, headers={"User-Agent": "cil-prediction-models/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload: dict[str, Any] = json.loads(resp.read().decode("utf-8"))

    if payload.get("error") and payload["error"]:
        raise RuntimeError(f"Kraken error for {pair}: {payload['error']}")

    result = payload.get("result") or {}
    series_key = None
    for k, v in result.items():
        if k != "last" and isinstance(v, list):
            series_key = k
            break
    if not series_key:
        raise RuntimeError(f"Unexpected Kraken OHLC payload keys: {list(result.keys())}")

    rows = result[series_key]
    # time, open, high, low, close, vwap, volume, count
    ts = []
    o, h, low, c, vol = [], [], [], [], []
    for row in rows:
        ts.append(pd.Timestamp(int(row[0]), unit="s", tz="UTC"))
        o.append(float(row[1]))
        h.append(float(row[2]))
        low.append(float(row[3]))
        c.append(float(row[4]))
        vol.append(float(row[6]))

    df = pd.DataFrame(
        {"open": o, "high": h, "low": low, "close": c, "volume_btc": vol},
        index=pd.DatetimeIndex(ts, name="date"),
    )
    df["volume_usdt"] = df["close"] * df["volume_btc"]
    return df.sort_index()


def fetch_kraken_ohlc_1h_deep(pair: str, *, target_rows: int = 4000) -> pd.DataFrame:
    """Paginate Kraken OHLC (720 bars/request max) until ~target_rows of 1h history."""
    pair = pair.strip().upper()
    chunks: list[pd.DataFrame] = []
    total = 0
    since: int | None = None
    for _ in range(40):
        url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=60&count=720"
        if since is not None:
            url += f"&since={since}"

        req = urllib.request.Request(url, headers={"User-Agent": "cil-prediction-models/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload: dict[str, Any] = json.loads(resp.read().decode("utf-8"))

        if payload.get("error") and payload["error"]:
            raise RuntimeError(f"Kraken error for {pair}: {payload['error']}")

        result = payload.get("result") or {}
        series_key = None
        for k, v in result.items():
            if k != "last" and isinstance(v, list):
                series_key = k
                break
        if not series_key:
            break

        rows = result[series_key]
        if not rows:
            break

        ts = []
        o, h, low, c, vol = [], [], [], [], []
        for row in rows:
            ts.append(pd.Timestamp(int(row[0]), unit="s", tz="UTC"))
            o.append(float(row[1]))
            h.append(float(row[2]))
            low.append(float(row[3]))
            c.append(float(row[4]))
            vol.append(float(row[6]))

        chunk = pd.DataFrame(
            {"open": o, "high": h, "low": low, "close": c, "volume_btc": vol},
            index=pd.DatetimeIndex(ts, name="date"),
        )
        chunk["volume_usdt"] = chunk["close"] * chunk["volume_btc"]
        chunk = chunk.sort_index()
        chunks.insert(0, chunk)

        total += len(chunk)
        oldest_open = int(chunk.index[0].timestamp())
        since = oldest_open - 720 * 3600
        if total >= target_rows:
            break

    if not chunks:
        return pd.DataFrame()

    out = pd.concat(chunks).sort_index()
    out = out[~out.index.duplicated(keep="last")]
    return out.iloc[-target_rows:] if len(out) > target_rows else out
