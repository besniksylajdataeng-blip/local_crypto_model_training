"""
Append one daily snapshot row to data/accumulated/coingecko_daily.csv.

Uses CoinGecko /global and /simple/price (free). Idempotent per UTC calendar date.
"""

from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from _io_util import project_root

BASE = "https://api.coingecko.com/api/v3"
SLEEP_SEC = 3.0
COLS = [
    "date",
    "btc_dominance_pct",
    "eth_dominance_pct",
    "total_market_cap_usd",
    "total_24h_volume_usd",
    "btc_price",
    "btc_market_cap",
    "btc_24h_change_pct",
    "eth_price",
    "eth_market_cap",
    "eth_24h_change_pct",
    "dot_price",
    "dot_market_cap",
    "dot_24h_change_pct",
    "pol_price",
    "pol_market_cap",
    "pol_24h_change_pct",
]


def _root() -> Path:
    return project_root()


def _accum_path() -> Path:
    d = _root() / "data" / "accumulated"
    d.mkdir(parents=True, exist_ok=True)
    return d / "coingecko_daily.csv"


def _get(url: str, params: dict[str, Any] | None = None) -> tuple[int, Any]:
    r = requests.get(url, params=params or {}, timeout=60)
    try:
        body = r.json()
    except Exception:
        body = r.text
    return r.status_code, body


def _get_retry(url: str, params: dict[str, Any] | None, label: str) -> tuple[int, Any]:
    delays = (0.0, 30.0, 60.0, 120.0)
    last: Any = None
    for d in delays:
        if d:
            print(f"{label}: sleep {d:.0f}s before retry (429/backoff)")
            time.sleep(d)
        code, body = _get(url, params)
        last = body
        if code != 429:
            return code, body
        print(f"{label}: HTTP 429")
    return 429, last


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _parse_simple_entry(d: dict[str, Any]) -> tuple[Any, Any, Any]:
    if not d:
        return "", "", ""
    return (
        d.get("usd", ""),
        d.get("usd_market_cap", ""),
        d.get("usd_24h_change", ""),
    )


def run() -> None:
    time.sleep(SLEEP_SEC)
    code_g, global_body = _get_retry(f"{BASE}/global", None, "global")
    if code_g != 200 or not isinstance(global_body, dict):
        raise RuntimeError(f"/global failed: HTTP {code_g} body={str(global_body)[:300]}")

    data = global_body.get("data") or {}
    mcp = data.get("market_cap_percentage") or {}
    tmc = (data.get("total_market_cap") or {}).get("usd", "")
    tvol = (data.get("total_volume") or {}).get("usd", "")

    btc_dom = mcp.get("btc", "")
    eth_dom = mcp.get("eth", "")

    time.sleep(SLEEP_SEC)
    ids_main = "bitcoin,ethereum,polkadot,matic-network"
    code_p, price_body = _get_retry(
        f"{BASE}/simple/price",
        {
            "ids": ids_main,
            "vs_currencies": "usd",
            "include_market_cap": "true",
            "include_24hr_vol": "true",
            "include_24hr_change": "true",
        },
        "simple/price main",
    )
    if code_p != 200 or not isinstance(price_body, dict):
        raise RuntimeError(f"/simple/price failed: HTTP {code_p} body={str(price_body)[:300]}")

    pol_raw = price_body.get("matic-network") or {}
    if not pol_raw:
        time.sleep(SLEEP_SEC)
        code_p2, alt = _get_retry(
            f"{BASE}/simple/price",
            {
                "ids": "polygon-ecosystem-token",
                "vs_currencies": "usd",
                "include_market_cap": "true",
                "include_24hr_vol": "true",
                "include_24hr_change": "true",
            },
            "simple/price POL fallback",
        )
        if code_p2 == 200 and isinstance(alt, dict):
            pol_raw = alt.get("polygon-ecosystem-token") or {}

    btc = price_body.get("bitcoin") or {}
    eth = price_body.get("ethereum") or {}
    dot = price_body.get("polkadot") or {}

    btc_p, btc_mc, btc_ch = _parse_simple_entry(btc)
    eth_p, eth_mc, eth_ch = _parse_simple_entry(eth)
    dot_p, dot_mc, dot_ch = _parse_simple_entry(dot)
    pol_p, pol_mc, pol_ch = _parse_simple_entry(pol_raw)

    day = _today_utc()
    row = {
        "date": day,
        "btc_dominance_pct": btc_dom,
        "eth_dominance_pct": eth_dom,
        "total_market_cap_usd": tmc,
        "total_24h_volume_usd": tvol,
        "btc_price": btc_p,
        "btc_market_cap": btc_mc,
        "btc_24h_change_pct": btc_ch,
        "eth_price": eth_p,
        "eth_market_cap": eth_mc,
        "eth_24h_change_pct": eth_ch,
        "dot_price": dot_p,
        "dot_market_cap": dot_mc,
        "dot_24h_change_pct": dot_ch,
        "pol_price": pol_p,
        "pol_market_cap": pol_mc,
        "pol_24h_change_pct": pol_ch,
    }

    path = _accum_path()
    existing_dates: set[str] = set()
    if path.exists():
        with path.open(newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for rec in r:
                if rec.get("date"):
                    existing_dates.add(rec["date"])

    if day in existing_dates:
        n = len(existing_dates)
        print(f"Row for {day} already exists in {path.name}. Skipping. Total rows: {n}.")
        return

    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new_file:
            w.writeheader()
        w.writerow(row)

    total = len(existing_dates) + 1
    print(f"Appended row for {day}. Total rows: {total}.")
    print("Sample row keys:", json.dumps({k: row[k] for k in COLS[:6]}, indent=2))


if __name__ == "__main__":
    run()
