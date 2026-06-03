"""
Fetch Binance USDT-margined futures funding rates + 4h open interest history (BTC & ETH).

Public endpoints — no API key. Rate-limited with sleep between pages.

  cd btc-model && python src/fetch_funding_oi.py

If Binance Futures is unreachable, script exits with error (try VPN / different network).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import urllib.error
import urllib.parse
import urllib.request

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

SOURCE_BINANCE = "Binance Futures public API (fapi.binance.com)"
SOURCE_BYBIT = "Bybit public API (api.bybit.com v5)"
SOURCE_OKX = "OKX public API (www.okx.com)"

DEFAULT_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def _get_json(url: str) -> Any:
    import json

    req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _bybit_ok(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    return int(payload.get("retCode", -1)) == 0


def fetch_funding_history(symbol: str, sleep_s: float = 0.5) -> pd.DataFrame:
    """Paginate fundingRate until empty. symbol e.g. ETHUSDT."""
    base = "https://fapi.binance.com/fapi/v1/fundingRate"
    rows: List[Dict[str, Any]] = []
    start: Optional[int] = None
    while True:
        q: Dict[str, Any] = {"symbol": symbol, "limit": 1000}
        if start is not None:
            q["startTime"] = start
        url = base + "?" + urllib.parse.urlencode(q)
        try:
            chunk = _get_json(url)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HTTP {e.code} for {url}: {e.reason}") from e
        except Exception as e:
            raise RuntimeError(f"Request failed: {url} ({e})") from e
        if not chunk:
            break
        rows.extend(chunk)
        last = int(chunk[-1]["fundingTime"])
        nxt = last + 1
        if start == nxt and len(chunk) < 1000:
            break
        start = nxt
        if len(chunk) < 1000:
            break
        time.sleep(sleep_s)
    if not rows:
        return pd.DataFrame(columns=["timestamp", "funding_rate"])
    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["fundingTime"], unit="ms", utc=True)
    df["funding_rate"] = pd.to_numeric(df["fundingRate"], errors="coerce")
    return df[["timestamp", "funding_rate"]].sort_values("timestamp").drop_duplicates(subset=["timestamp"])


def fetch_open_interest_hist(symbol: str, period: str = "4h", sleep_s: float = 0.5) -> pd.DataFrame:
    """Paginate openInterestHist (4h buckets)."""
    base = "https://fapi.binance.com/futures/data/openInterestHist"
    rows: List[Dict[str, Any]] = []
    start: Optional[int] = None
    while True:
        q: Dict[str, Any] = {"symbol": symbol, "period": period, "limit": 500}
        if start is not None:
            q["startTime"] = start
        url = base + "?" + urllib.parse.urlencode(q)
        try:
            chunk = _get_json(url)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HTTP {e.code} for {url}: {e.reason}") from e
        if not chunk:
            break
        rows.extend(chunk)
        last = int(chunk[-1]["timestamp"])
        nxt = last + 1
        if start == nxt and len(chunk) < 500:
            break
        start = nxt
        if len(chunk) < 500:
            break
        time.sleep(sleep_s)
    if not rows:
        return pd.DataFrame(columns=["timestamp", "open_interest", "open_interest_value"])
    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    df["open_interest"] = pd.to_numeric(df.get("sumOpenInterest"), errors="coerce")
    df["open_interest_value"] = pd.to_numeric(df.get("sumOpenInterestValue"), errors="coerce")
    return df[["timestamp", "open_interest", "open_interest_value"]].sort_values("timestamp").drop_duplicates(
        subset=["timestamp"]
    )


def _okx_inst_id(binance_symbol: str) -> str:
    m = {"BTCUSDT": "BTC-USDT-SWAP", "ETHUSDT": "ETH-USDT-SWAP"}
    if binance_symbol not in m:
        raise ValueError(f"Unsupported symbol for OKX mapping: {binance_symbol}")
    return m[binance_symbol]


def fetch_funding_history_okx(binance_symbol: str, sleep_s: float = 0.5) -> pd.DataFrame:
    """OKX /api/v5/public/funding-rate-history (paginate with `after` = min fundingTime for older pages)."""
    inst = _okx_inst_id(binance_symbol)
    base = "https://www.okx.com/api/v5/public/funding-rate-history"
    rows: List[Dict[str, Any]] = []
    after: Optional[str] = None
    while True:
        q: Dict[str, str] = {"instId": inst, "limit": "100"}
        if after is not None:
            q["after"] = after
        url = base + "?" + urllib.parse.urlencode(q)
        payload = _get_json(url)
        if str(payload.get("code")) != "0":
            raise RuntimeError(f"OKX funding error: {payload}")
        data = payload.get("data") or []
        if not data:
            break
        rows.extend(data)
        ts = [int(x["fundingTime"]) for x in data if x.get("fundingTime") is not None]
        if not ts:
            break
        oldest = min(ts)
        if len(data) < 100:
            break
        after = str(oldest)
        time.sleep(sleep_s)
    if not rows:
        return pd.DataFrame(columns=["timestamp", "funding_rate"])
    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["fundingTime"].astype("int64"), unit="ms", utc=True)
    df["funding_rate"] = pd.to_numeric(df["fundingRate"], errors="coerce")
    return df[["timestamp", "funding_rate"]].sort_values("timestamp").drop_duplicates(subset=["timestamp"])


def fetch_open_interest_hist_okx(binance_symbol: str, sleep_s: float = 0.5) -> pd.DataFrame:
    """OKX rubik open-interest-history, period 4H (paginate with `after` = min bucket ts)."""
    inst = _okx_inst_id(binance_symbol)
    base = "https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history"
    rows_raw: List[List[Any]] = []
    after: Optional[str] = None
    seen_mins: set[int] = set()
    while True:
        q: Dict[str, str] = {"instId": inst, "period": "4H", "limit": "100"}
        if after is not None:
            q["after"] = after
        url = base + "?" + urllib.parse.urlencode(q)
        payload = _get_json(url)
        if str(payload.get("code")) != "0":
            raise RuntimeError(f"OKX OI error: {payload}")
        data = payload.get("data") or []
        if not data:
            break
        ts = [int(x[0]) for x in data if len(x) > 0]
        if not ts:
            break
        oldest = min(ts)
        if oldest in seen_mins:
            break
        seen_mins.add(oldest)
        rows_raw.extend(data)
        if len(data) < 100:
            break
        nxt = str(oldest)
        if after == nxt:
            break
        after = nxt
        time.sleep(sleep_s)
    if not rows_raw:
        return pd.DataFrame(columns=["timestamp", "open_interest", "open_interest_value"])
    ts_list = [int(r[0]) for r in rows_raw]
    oi = [float(r[1]) for r in rows_raw]
    oi_usd = [float(r[3]) if len(r) > 3 else float("nan") for r in rows_raw]
    df = pd.DataFrame(
        {"timestamp": pd.to_datetime(ts_list, unit="ms", utc=True), "open_interest": oi, "open_interest_value": oi_usd}
    )
    return df.sort_values("timestamp").drop_duplicates(subset=["timestamp"])


def fetch_funding_history_bybit(symbol: str, sleep_s: float = 0.5) -> pd.DataFrame:
    """Paginate Bybit /v5/market/funding/history (newest→older via endTime)."""
    base = "https://api.bybit.com/v5/market/funding/history"
    rows: List[Dict[str, Any]] = []
    end_time: Optional[int] = None
    while True:
        q: Dict[str, Any] = {"category": "linear", "symbol": symbol, "limit": 200}
        if end_time is not None:
            q["endTime"] = end_time
        url = base + "?" + urllib.parse.urlencode(q)
        try:
            payload = _get_json(url)
        except Exception as e:
            raise RuntimeError(f"Bybit funding request failed: {url} ({e})") from e
        if not _bybit_ok(payload):
            raise RuntimeError(f"Bybit funding error retMsg={payload}")
        lst = (payload.get("result") or {}).get("list") or []
        if not lst:
            break
        rows.extend(lst)
        ts = [int(x["fundingRateTimestamp"]) for x in lst if x.get("fundingRateTimestamp") is not None]
        if not ts:
            break
        nxt_end = min(ts) - 1
        if end_time == nxt_end:
            break
        end_time = nxt_end
        if len(lst) < 200:
            break
        time.sleep(sleep_s)
    if not rows:
        return pd.DataFrame(columns=["timestamp", "funding_rate"])
    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["fundingRateTimestamp"].astype("int64"), unit="ms", utc=True)
    df["funding_rate"] = pd.to_numeric(df["fundingRate"], errors="coerce")
    return df[["timestamp", "funding_rate"]].sort_values("timestamp").drop_duplicates(subset=["timestamp"])


def fetch_open_interest_hist_bybit(symbol: str, interval: str = "4h", sleep_s: float = 0.5) -> pd.DataFrame:
    """Paginate Bybit /v5/market/open-interest."""
    base = "https://api.bybit.com/v5/market/open-interest"
    rows: List[Dict[str, Any]] = []
    end_time: Optional[int] = None
    while True:
        q: Dict[str, Any] = {"category": "linear", "symbol": symbol, "intervalTime": interval, "limit": 200}
        if end_time is not None:
            q["endTime"] = end_time
        url = base + "?" + urllib.parse.urlencode(q)
        payload = _get_json(url)
        if not _bybit_ok(payload):
            raise RuntimeError(f"Bybit OI error retMsg={payload}")
        lst = (payload.get("result") or {}).get("list") or []
        if not lst:
            break
        rows.extend(lst)
        ts = [int(x["timestamp"]) for x in lst if x.get("timestamp") is not None]
        if not ts:
            break
        nxt_end = min(ts) - 1
        if end_time == nxt_end:
            break
        end_time = nxt_end
        if len(lst) < 200:
            break
        time.sleep(sleep_s)
    if not rows:
        return pd.DataFrame(columns=["timestamp", "open_interest", "open_interest_value"])
    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["timestamp"].astype("int64"), unit="ms", utc=True)
    df["open_interest"] = pd.to_numeric(df.get("openInterest"), errors="coerce")
    # Bybit returns OI in contracts; value field may be missing — duplicate as NaN column for schema parity
    if "openInterestValue" in df.columns:
        df["open_interest_value"] = pd.to_numeric(df["openInterestValue"], errors="coerce")
    else:
        df["open_interest_value"] = np.nan
    return df[["timestamp", "open_interest", "open_interest_value"]].sort_values("timestamp").drop_duplicates(
        subset=["timestamp"]
    )


def _print_df_summary(name: str, path: Path, df: pd.DataFrame) -> None:
    print(f"\n=== {name} ===")
    print(f"Path: {path}")
    print(f"Rows: {len(df)}")
    if len(df):
        print(f"Range: {df['timestamp'].min()} .. {df['timestamp'].max()}")
        print("Sample:")
        print(df.head(3).to_string(index=False))
    else:
        print("(empty)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch funding + OI (BTC/ETH); Binance with Bybit fallback")
    parser.add_argument("--sleep", type=float, default=0.5, help="Seconds between paginated requests")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    use_source = SOURCE_BINANCE
    use_okx = False

    pairs = [("BTCUSDT", "btc"), ("ETHUSDT", "eth")]
    for sym, tag in pairs:
        fdf: pd.DataFrame
        odf: pd.DataFrame
        if not use_okx:
            try:
                fdf = fetch_funding_history(sym, sleep_s=args.sleep)
            except Exception as e:
                err = str(e)
                if "451" in err or "HTTP" in err or "403" in err:
                    print(f"Binance funding unavailable ({err}); falling back to OKX for {sym}.", file=sys.stderr)
                    use_source = SOURCE_OKX
                    use_okx = True
                    fdf = fetch_funding_history_okx(sym, sleep_s=args.sleep)
                else:
                    print(f"ERROR fetching funding {sym}: {e}", file=sys.stderr)
                    raise SystemExit(1)
        else:
            fdf = fetch_funding_history_okx(sym, sleep_s=args.sleep)
        p = DATA_DIR / f"{tag}_funding_rates.csv"
        fdf.to_csv(p, index=False)
        _print_df_summary(f"{tag.upper()} funding", p, fdf)

        if not use_okx:
            try:
                odf = fetch_open_interest_hist(sym, period="4h", sleep_s=args.sleep)
            except Exception as e:
                err = str(e)
                if "451" in err or "HTTP" in err or "403" in err:
                    print(f"Binance OI unavailable ({err}); falling back to OKX for {sym}.", file=sys.stderr)
                    use_source = SOURCE_OKX
                    use_okx = True
                    odf = fetch_open_interest_hist_okx(sym, sleep_s=args.sleep)
                else:
                    print(f"ERROR fetching OI {sym}: {e}", file=sys.stderr)
                    raise SystemExit(1)
        else:
            odf = fetch_open_interest_hist_okx(sym, sleep_s=args.sleep)
        p2 = DATA_DIR / f"{tag}_open_interest_4h.csv"
        odf.to_csv(p2, index=False)
        _print_df_summary(f"{tag.upper()} open interest 4h", p2, odf)

    print(f"\nData source used: {use_source}")
    print("\nDone.")


if __name__ == "__main__":
    main()
