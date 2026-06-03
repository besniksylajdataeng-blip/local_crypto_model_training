"""
Insert only **new** 1h OHLCV rows into Supabase ``*_candles_1hr`` so tables stay current.

1) **Local CSV (repo ``data/``):** ``Bitstamp_SNXUSD_1h.csv``, ``Bitstamp_KNCUSD_1h.csv``,
   ``Bitstamp_CHZUSD_1h.csv`` when present -- rows with ``time_unix`` in
   ``(db_max, end_ts]`` are inserted first.
2) **API chain** (first source that returns data for the remaining gap), per user order:
   Binance klines (USDT) -> CryptoCompare histohour (USD) -> Bitstamp OHLC -> OKX -> KuCoin.

Inserts use ``upsert(..., on_conflict='time_unix', ignore_duplicates=True)`` (ON CONFLICT DO NOTHING).

End timestamp: last **fully closed** UTC hour (``floor(now_utc/h)*h - 3600``).

Loads ``SUPABASE_URL`` / ``SUPABASE_KEY`` from repo-root ``.env`` / ``.env.txt`` (via ``runtime_env``).

Usage:
  python prediction_models/backfill_candle_deltas.py
  python prediction_models/backfill_candle_deltas.py --dry-run
  python prediction_models/backfill_candle_deltas.py --only eos,fil
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "prediction_models") not in sys.path:
    sys.path.insert(0, str(REPO / "prediction_models"))

import seed_supabase_candles as seed  # noqa: E402
from runtime_env import load_env, supabase_client  # noqa: E402

BATCH = 500
# Post-Kraken-CSV gap for EOS starts 2025-07-01 00:00 UTC (Supabase validation helper).
EOS_POST_JUNE_2025_TS = int(datetime(2025, 7, 1, 0, 0, tzinfo=timezone.utc).timestamp())

# Binance / OKX / KuCoin use USDT; user accepted USDT for USD parity.
BINANCE_SYMBOL: dict[str, str] = {
    "fil": "FILUSDT",
    "snx": "SNXUSDT",
    "chz": "CHZUSDT",
    "zec": "ZECUSDT",
    "eos": "EOSUSDT",
    "flow": "FLOWUSDT",
    "knc": "KNCUSDT",
}
CRYPTOCOMPARE_FSYM: dict[str, str] = {k: k.upper() for k in BINANCE_SYMBOL}
OKX_INST: dict[str, str] = {k: f"{k.upper()}-USDT" for k in BINANCE_SYMBOL}
# KuCoin: EOS spot pair not available on many regions; script tries symbol then skips.
KUCOIN_SYMBOL: dict[str, str] = {k: f"{k.upper()}-USDT" for k in BINANCE_SYMBOL}
BITSTAMP_PAIR: dict[str, str] = {
    "fil": "filusd",
    "snx": "snxusd",
    "chz": "chzusd",
    "zec": "zecusd",
    "eos": "eosusd",
    "flow": "flowusd",
    "knc": "kncusd",
}

UA = "backfill-candle-deltas/1.0"


def _request_body(url: str, *, timeout: int = 90) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def last_closed_hour_end_ts() -> int:
    now = datetime.now(timezone.utc)
    hour_open = int(now.timestamp() // 3600 * 3600)
    return hour_open - 3600


def table_count(sb: Any, table: str) -> int:
    r = sb.table(table).select("*", count="exact").limit(0).execute()
    c = getattr(r, "count", None)
    return int(c) if c is not None else 0


def query_max_time_unix(sb: Any, table: str) -> int | None:
    row = (
        sb.table(table)
        .select("time_unix")
        .order("time_unix", desc=True)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not row:
        return None
    return int(row[0]["time_unix"])


def insert_ignore_batches(sb: Any, table: str, rows: list[dict[str, Any]], *, dry_run: bool) -> None:
    if dry_run or not rows:
        return
    for i in range(0, len(rows), BATCH):
        chunk = rows[i : i + BATCH]
        sb.table(table).upsert(chunk, on_conflict="time_unix", ignore_duplicates=True).execute()
        time.sleep(0.01)


def load_data_folder_csv_rows(slug: str) -> list[dict[str, Any]]:
    """
    Prefer ``REPO/data/Bitstamp_{SLUG}USD_1h.csv`` (current exports), then ``find_bitstamp_csv``.
    """
    tag = slug.upper()
    candidates = [
        REPO / "data" / f"Bitstamp_{tag}USD_1h.csv",
        REPO / "data" / f"bitstamp_{tag.lower()}usd_1h.csv",
    ]
    for p in candidates:
        if p.is_file():
            return seed.parse_bitstamp_csv(p)
    names = seed.BITSTAMP_CSV_NAMES.get(slug, [])
    for d in (REPO / "data", REPO, REPO / "downloads", Path.home() / "Downloads"):
        for nm in names:
            p = d / nm
            if p.is_file():
                return seed.parse_bitstamp_csv(p)
    found = seed.find_bitstamp_csv(
        slug, [REPO / "data", REPO, REPO / "downloads", Path.home() / "Downloads"]
    )
    if found:
        return seed.parse_bitstamp_csv(found)
    return []


def filter_delta(rows: list[dict[str, Any]], db_max: int | None, end_ts: int) -> list[dict[str, Any]]:
    lo = (db_max or 0) + 3600
    out = [r for r in rows if lo <= r["time_unix"] <= end_ts]
    out.sort(key=lambda r: r["time_unix"])
    return out


# --- API fetchers: return rows with time_unix in [start_sec, end_sec] ---


def _row_from_ohlcv(ts: int, o: float, h: float, low: float, c: float, v: float) -> dict[str, Any]:
    return {
        "time_unix": int(ts),
        "open": float(o),
        "high": float(h),
        "low": float(low),
        "close": float(c),
        "volume": float(v),
        "trades_count": 0,
    }


def fetch_binance(symbol: str, start_sec: int, end_sec: int) -> list[dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    cur_ms = start_sec * 1000
    end_ms = end_sec * 1000
    safety = 0
    while cur_ms <= end_ms and safety < 5000:
        safety += 1
        url = (
            "https://api.binance.com/api/v3/klines"
            f"?symbol={symbol}&interval=1h&startTime={int(cur_ms)}&limit=1000"
        )
        try:
            data = _request_body(url)
        except urllib.error.HTTPError:
            raise
        if not isinstance(data, list) or not data:
            break
        for k in data:
            ot = int(k[0]) // 1000
            if start_sec <= ot <= end_sec:
                out[ot] = _row_from_ohlcv(ot, k[1], k[2], k[3], k[4], k[5])
        last_open = int(data[-1][0]) // 1000
        last_close = int(data[-1][6])
        nxt = last_close + 1
        if last_open >= end_sec:
            break
        cur_ms = nxt
        if cur_ms > end_ms:
            break
        time.sleep(0.05 + random.random() * 0.05)
    return [out[t] for t in sorted(out)]


def fetch_cryptocompare(fsym: str, start_sec: int, end_sec: int) -> list[dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    to_ts = end_sec
    safety = 0
    while safety < 2000:
        safety += 1
        url = (
            "https://min-api.cryptocompare.com/data/v2/histohour"
            f"?fsym={fsym}&tsym=USD&limit=2000&toTs={int(to_ts)}"
        )
        j = _request_body(url)
        if j.get("Response") == "Error":
            raise RuntimeError(str(j.get("Message", j)))
        arr = (j.get("Data") or {}).get("Data") or []
        if not arr:
            break
        for item in arr:
            ts = int(item["time"])
            if start_sec <= ts <= end_sec:
                vf = float(item.get("volumefrom") or 0)
                out[ts] = _row_from_ohlcv(
                    ts,
                    item["open"],
                    item["high"],
                    item["low"],
                    item["close"],
                    vf,
                )
        oldest = int(arr[0]["time"])
        if oldest <= start_sec:
            break
        to_ts = oldest - 1
        time.sleep(0.08 + random.random() * 0.08)
    return [out[t] for t in sorted(out)]


def fetch_bitstamp(pair_lc: str, start_sec: int, end_sec: int) -> list[dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    cur = start_sec
    safety = 0
    while cur <= end_sec and safety < 5000:
        safety += 1
        url = (
            f"https://www.bitstamp.net/api/v2/ohlc/{pair_lc}/"
            f"?step=3600&limit=1000&start={int(cur)}"
        )
        try:
            payload = _request_body(url)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise RuntimeError("bitstamp_404") from e
            raise
        data = (payload.get("data") or {}).get("ohlc") or []
        if not data:
            break
        last_ts = 0
        for item in data:
            ts = int(item["timestamp"])
            last_ts = max(last_ts, ts)
            if start_sec <= ts <= end_sec:
                out[ts] = _row_from_ohlcv(
                    ts,
                    item["open"],
                    item["high"],
                    item["low"],
                    item["close"],
                    item["volume"],
                )
        cur = last_ts + 3600
        if len(data) < 1000:
            break
        time.sleep(0.08 + random.random() * 0.06)
    return [out[t] for t in sorted(out)]


def fetch_okx(inst_id: str, start_sec: int, end_sec: int) -> list[dict[str, Any]]:
    """Paginate backward with ``before`` (exclusive ms); payloads are newest-first."""
    out: dict[int, dict[str, Any]] = {}
    before_ms = (end_sec + 7200) * 1000
    safety = 0
    while safety < 5000:
        safety += 1
        url = (
            "https://www.okx.com/api/v5/market/history-candles"
            f"?instId={urllib.parse.quote(inst_id)}&bar=1H&limit=100&before={int(before_ms)}"
        )
        j = _request_body(url)
        if j.get("code") != "0":
            raise RuntimeError(f"okx_{j.get('code')}:{j.get('msg')}")
        rows = j.get("data") or []
        if not rows:
            break
        batch_min_ms = min(int(r[0]) for r in rows)
        for row in rows:
            ts = int(row[0]) // 1000
            if start_sec <= ts <= end_sec:
                out[ts] = _row_from_ohlcv(ts, row[1], row[2], row[3], row[4], row[5])
        if batch_min_ms // 1000 < start_sec:
            break
        before_ms = batch_min_ms
        time.sleep(0.06 + random.random() * 0.06)
    return [out[t] for t in sorted(out)]


def fetch_kucoin(symbol: str, start_sec: int, end_sec: int) -> list[dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    cur = start_sec
    safety = 0
    while cur <= end_sec and safety < 5000:
        safety += 1
        span_sec = (1500 - 1) * 3600
        chunk_end = min(cur + span_sec, end_sec)
        url = (
            "https://api.kucoin.com/api/v1/market/candles"
            f"?symbol={urllib.parse.quote(symbol)}&type=1hour"
            f"&startAt={int(cur)}&endAt={int(chunk_end)}"
        )
        j = _request_body(url)
        if j.get("code") != "200000":
            raise RuntimeError(f"kucoin_{j.get('code')}:{j.get('msg')}")
        data = j.get("data") or []
        if not data:
            break
        max_ts = cur
        for row in data:
            ts = int(row[0])
            max_ts = max(max_ts, ts)
            if start_sec <= ts <= end_sec:
                # KuCoin: [time, open, close, high, low, volume, turnover]
                out[ts] = _row_from_ohlcv(ts, row[1], row[3], row[4], row[2], row[5])
        if max_ts >= end_sec:
            break
        cur = max_ts + 3600
        if cur > end_sec:
            break
        time.sleep(0.08 + random.random() * 0.06)
    return [out[t] for t in sorted(out)]


def fetch_gap_via_apis(slug: str, start_sec: int, end_sec: int) -> tuple[list[dict[str, Any]], str]:
    if start_sec > end_sec:
        return [], "none"

    fsym = CRYPTOCOMPARE_FSYM[slug]
    bsym = BINANCE_SYMBOL[slug]
    okx_inst = OKX_INST[slug]
    kcsym = KUCOIN_SYMBOL[slug]
    bpair = BITSTAMP_PAIR[slug]

    chain: list[tuple[str, Any]] = [
        ("binance", lambda: fetch_binance(bsym, start_sec, end_sec)),
        ("cryptocompare", lambda: fetch_cryptocompare(fsym, start_sec, end_sec)),
        ("bitstamp", lambda: fetch_bitstamp(bpair, start_sec, end_sec)),
        ("okx", lambda: fetch_okx(okx_inst, start_sec, end_sec)),
        ("kucoin", lambda: fetch_kucoin(kcsym, start_sec, end_sec)),
    ]

    errs: list[str] = []
    for name, fn in chain:
        try:
            rows = fn()
        except urllib.error.HTTPError as e:
            errs.append(f"{name}:HTTP{e.code}")
            continue
        except RuntimeError as e:
            errs.append(f"{name}:{e}")
            continue
        except Exception as e:
            errs.append(f"{name}:{type(e).__name__}:{e}")
            continue
        if rows:
            return rows, name
    return [], "FAILED(" + "; ".join(errs) + ")"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--only",
        type=str,
        default="",
        help="Comma-separated slugs (default all): fil,snx,chz,zec,eos,flow,knc",
    )
    args = ap.parse_args()

    load_env()

    only = {x.strip().lower() for x in args.only.split(",") if x.strip()}
    slugs = [s for s in seed.ALL_SLUGS if not only or s in only]
    end_ts = last_closed_hour_end_ts()

    sb = supabase_client()

    print(f"Delta window ends at last closed UTC hour open: {end_ts} ({datetime.fromtimestamp(end_ts, tz=timezone.utc)})")
    if args.dry_run:
        print("[dry-run] fetch + count-only; no inserts")

    summaries: list[dict[str, Any]] = []

    for slug in slugs:
        tbl = seed.TABLE.format(slug=slug)
        db_max_before = query_max_time_unix(sb, tbl)
        count_before = table_count(sb, tbl)

        merged: dict[int, dict[str, Any]] = {}
        notes: list[str] = []

        csv_all = load_data_folder_csv_rows(slug)
        csv_delta = filter_delta(csv_all, db_max_before, end_ts)
        if csv_delta:
            notes.append(f"local_csv:{len(csv_delta)}")

        pending_max = db_max_before or 0
        if csv_delta:
            pending_max = max(pending_max, max(r["time_unix"] for r in csv_delta))
        api_start = pending_max + 3600

        api_rows: list[dict[str, Any]] = []
        api_src = "none"
        if api_start <= end_ts:
            api_rows, api_src = fetch_gap_via_apis(slug, api_start, end_ts)
            if api_rows:
                notes.append(f"api:{api_src}:{len(api_rows)}")
            elif api_src.startswith("FAILED"):
                notes.append(api_src)
                print(f"{slug.upper()} WARN {api_src}", file=sys.stderr)

        for r in api_rows:
            merged[r["time_unix"]] = r
        for r in csv_delta:
            merged[r["time_unix"]] = r

        insert_rows = [merged[k] for k in sorted(merged)]
        if insert_rows:
            verb = "would insert" if args.dry_run else "inserting"
            print(f"{slug.upper()}: {verb} up to {len(insert_rows)} rows ({'; '.join(notes) or 'noop'})...")
            insert_ignore_batches(sb, tbl, insert_rows, dry_run=args.dry_run)
        else:
            print(f"{slug.upper()}: already current (max_db={db_max_before}); no delta")

        if args.dry_run:
            count_after = count_before
            inserted_est = len(insert_rows)
            db_max_after = db_max_before
            if insert_rows:
                mx = max(r["time_unix"] for r in insert_rows)
                if db_max_after is None or mx > db_max_after:
                    db_max_after = mx
        else:
            db_max_after = query_max_time_unix(sb, tbl)
            count_after = table_count(sb, tbl)
            inserted_est = count_after - count_before

        src_label = "; ".join(notes) if notes else "-"
        summaries.append(
            {
                "slug": slug.upper(),
                "api_worked": src_label,
                "inserted_est": inserted_est,
                "rows_attempted": len(insert_rows),
                "max_before": db_max_before,
                "max_after": db_max_after,
                "count_after": count_after,
                "notes": "; ".join(notes),
            }
        )

        time.sleep(0.1)

    print("\n=== Summary ===\n")
    print(
        "| Asset | API / source | Rows attempted | Count delta | Max TS before -> after (UTC) | Total rows |"
    )
    print("|-------|----------------|----------------|-------------|------------------------------|------------|")
    for s in summaries:
        mb = (
            datetime.fromtimestamp(int(s["max_before"]), tz=timezone.utc).isoformat()
            if s["max_before"]
            else "-"
        )
        ma = (
            datetime.fromtimestamp(int(s["max_after"]), tz=timezone.utc).isoformat()
            if s["max_after"]
            else "-"
        )
        print(
            f"| {s['slug']} | {s['api_worked']} | {s['rows_attempted']} | {s['inserted_est']} | "
            f"{mb} -> {ma} | {s['count_after']} |"
        )

    if not args.dry_run and sb and (not only or "eos" in only):
        ge = EOS_POST_JUNE_2025_TS
        eco = (
            sb.table("eos_candles_1hr")
            .select("*", count="exact")
            .gte("time_unix", ge)
            .limit(0)
            .execute()
        )
        ec = getattr(eco, "count", None) or 0
        mxrow = (
            sb.table("eos_candles_1hr")
            .select("time_unix")
            .order("time_unix", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        mxts = int(mxrow[0]["time_unix"]) if mxrow else None
        mxdt = datetime.fromtimestamp(mxts, tz=timezone.utc) if mxts else None
        now_ts = int(datetime.now(timezone.utc).timestamp())
        lag_h = (now_ts - mxts) / 3600 if mxts else None
        print("\n=== EOS post-2025-07-01 check ===\n")
        print(f"time_unix >= {ge} (2025-07-01 UTC): count = {ec}")
        print(f"max(time_unix) = {mxts} ({mxdt}), lag vs now ~ {lag_h:.1f} h" if mxts else "empty")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
