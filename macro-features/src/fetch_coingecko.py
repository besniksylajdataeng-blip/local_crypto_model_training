"""
CoinGecko public API (free tier, no key).

Public plan restriction (error_code 10012): history is limited to a rolling window of about
the last 365 days from \"now\" (requests that ask for older `from` dates return HTTP 401).
This module therefore downloads ~daily points for that trailing window only.
"""

from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from typing import Any

import requests

from _io_util import raw_dir

BASE = "https://api.coingecko.com/api/v3"
SLEEP_SEC = 12.0
SNAPSHOT_COOLDOWN_SEC = 20.0
PUBLIC_HISTORY_SECONDS = 363 * 24 * 3600  # CoinGecko public plan: rolling ~365d window


def _get(url: str, params: dict[str, Any] | None = None) -> tuple[int, Any]:
    r = requests.get(url, params=params or {}, timeout=120)
    try:
        body = r.json()
    except Exception:
        body = r.text
    return r.status_code, body


def _sleep(sec: float | None = None):
    time.sleep(sec if sec is not None else SLEEP_SEC)


def _get_with_retries(url: str, params: dict[str, Any], label: str) -> tuple[int, Any]:
    delays = (45.0, 90.0, 120.0)
    body: Any = None
    code = 0
    for attempt, extra in enumerate([0.0, *delays]):
        if extra:
            print(f"CoinGecko {label}: sleeping {extra:.0f}s after rate limit / retry (attempt {attempt + 1})")
            time.sleep(extra)
        code, body = _get(url, params=params)
        if code != 429:
            return code, body
        msg = body if isinstance(body, dict) else str(body)[:200]
        print(f"CoinGecko {label}: HTTP 429 {msg}")
    return 429, body


def _fetch_market_chart_public_trailing(coin_id: str) -> tuple[str, dict[str, Any] | None, str]:
    """
    Returns (status, body_or_none, notes). Uses /market_chart/range on the allowed trailing window.
    """
    now = int(datetime.now(tz=timezone.utc).timestamp())
    t0 = now - PUBLIC_HISTORY_SECONDS
    url = f"{BASE}/coins/{coin_id}/market_chart/range"
    params = {"vs_currency": "usd", "from": str(t0), "to": str(now)}
    tag = f"{coin_id} trailing_365d"
    code, body = _get_with_retries(url, params, tag)
    if code == 429:
        return "RATE_LIMIT", None, "HTTP 429 after retries"
    if code != 200:
        return f"HTTP_{code}", None, str(body)[:300]
    if not isinstance(body, dict):
        return "ERROR", None, "unexpected body type"
    err = (body.get("error") or {}).get("status") if isinstance(body.get("error"), dict) else None
    if err:
        return "ERROR", None, str(err)[:300]
    prices = body.get("prices") or []
    if not prices:
        return "EMPTY", None, "no prices returned"
    d0 = datetime.fromtimestamp(t0, tz=timezone.utc).date()
    d1 = datetime.fromtimestamp(now, tz=timezone.utc).date()
    return "OK", body, f"public_plan_window {d0} -> {d1} (~{len(prices)} points)"


def _ms_to_date(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")


def run() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    raw = raw_dir()

    def append_row(
        source: str,
        status: str,
        records: int,
        date_start: str,
        date_end: str,
        path: str,
        notes: str,
    ):
        out.append(
            {
                "source": source,
                "status": status,
                "records": records,
                "date_start": date_start,
                "date_end": date_end,
                "needs_key": False,
                "key_present": False,
                "path": path,
                "notes": notes,
            }
        )

    # 1) /global snapshot
    try:
        code, body = _get(f"{BASE}/global")
        print(f"\n--- CoinGecko /global: status={code} (first 800 chars of JSON) ---")
        txt = json.dumps(body, indent=2) if isinstance(body, (dict, list)) else str(body)
        print(txt[:800])
        path = raw / "coingecko_global_snapshot.json"
        path.write_text(json.dumps(body, indent=2), encoding="utf-8")
        recs = 1 if code == 200 and isinstance(body, dict) else 0
        append_row(
            "CoinGecko /global",
            "OK" if code == 200 else f"HTTP_{code}",
            recs,
            "",
            "",
            str(path),
            "snapshot only (not a time series)",
        )
    except Exception as e:
        append_row("CoinGecko /global", "ERROR", 0, "", "", "", repr(e))

    _sleep()
    print(f"CoinGecko: cooling down {SNAPSHOT_COOLDOWN_SEC:.0f}s before history endpoints to reduce 429s")
    time.sleep(SNAPSHOT_COOLDOWN_SEC)

    # 2) /global/decentralized_finance_defi (called in spec; save for inspection)
    try:
        code, body = _get(f"{BASE}/global/decentralized_finance_defi")
        print(f"\n--- CoinGecko /global/decentralized_finance_defi: status={code} ---")
        txt = json.dumps(body, indent=2) if isinstance(body, (dict, list)) else str(body)
        print(txt[:800])
        path = raw / "coingecko_defi_snapshot.json"
        path.write_text(json.dumps(body, indent=2), encoding="utf-8")
        append_row(
            "CoinGecko DeFi snapshot",
            "OK" if code == 200 else f"HTTP_{code}",
            1 if code == 200 else 0,
            "",
            "",
            str(path),
            "snapshot JSON (not required by README table but useful)",
        )
    except Exception as e:
        append_row("CoinGecko DeFi snapshot", "ERROR", 0, "", "", "", repr(e))

    _sleep()
    time.sleep(SNAPSHOT_COOLDOWN_SEC)

    coins = (
        ("bitcoin", "btc"),
        ("polkadot", "dot"),
        ("ethereum", "eth"),
    )

    for coin_id, label in coins:
        _sleep()
        row_base = f"CoinGecko {label.upper()} market_chart"
        try:
            st, body, note = _fetch_market_chart_public_trailing(coin_id)
            if st != "OK" or body is None:
                append_row(row_base, st, 0, "", "", "", note)
                continue

            prices = body.get("prices") or []
            caps = body.get("market_caps") or []
            vols = body.get("total_volumes") or []

            print(f"\n--- CoinGecko {coin_id} market_chart: first 5 price points ---")
            print(json.dumps(prices[:5], indent=2))

            mc_by = {int(a[0]): a[1] for a in caps}
            vol_by = {int(a[0]): a[1] for a in vols}
            n = len(prices)
            date_start = _ms_to_date(prices[0][0]) if prices else ""
            date_end = _ms_to_date(prices[-1][0]) if prices else ""

            print(
                f"CoinGecko {coin_id}: points={n} price_range={date_start} -> {date_end} "
                f"(public API: trailing ~365d /market_chart/range)"
            )

            path = raw / f"coingecko_{label}_market_chart.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["timestamp_ms", "date_utc", "price_usd", "market_cap_usd", "total_volume_usd"])
                for pt in prices:
                    ts = int(pt[0])
                    pr = pt[1] if len(pt) > 1 else ""
                    mc = mc_by.get(ts, "")
                    vol = vol_by.get(ts, "")
                    w.writerow([ts, _ms_to_date(ts), pr, mc, vol])

            append_row(row_base, "OK", n, date_start, date_end, str(path), f"saved {path.name}; {note}")
        except Exception as e:
            append_row(row_base, "ERROR", 0, "", "", "", repr(e))

    return out


if __name__ == "__main__":
    for r in run():
        print(r)
