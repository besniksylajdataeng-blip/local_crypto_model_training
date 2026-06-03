"""
Seed Supabase *_candles_1hr for FIL, SNX, CHZ, ZEC, EOS, FLOW, KNC.

Deep history: Kraken ``Kraken_OHLCVT/master_q4/{PAIR}_60.csv`` (headerless 1h).
Kraken public ``/OHLC`` only returns ~721 recent candles (``since`` does not paginate full history).

SNX / KNC / CHZ: optional Bitstamp CSV (search ``--bitstamp-dir``, Downloads, repo). Parsed CSV rows
**overwrite** same ``time_unix`` as Kraken CSV where overlapping.

Always merges latest Kraken REST OHLC (~720h) as a freshness tip.

Loads ``SUPABASE_URL`` / ``SUPABASE_KEY`` from repo-root ``.env`` or ``.env.txt``.

Usage:
  python prediction_models/seed_supabase_candles.py
  python prediction_models/seed_supabase_candles.py --bitstamp-dir "%USERPROFILE%\\Downloads"
  python prediction_models/seed_supabase_candles.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pandas as pd

REPO = Path(__file__).resolve().parents[1]

if str(REPO / "prediction_models") not in sys.path:
    sys.path.insert(0, str(REPO / "prediction_models"))

from runtime_env import load_env, supabase_client  # noqa: E402

BATCH = 500
TARGET_MIN_READY = 720

BITSTAMP_API = "https://www.bitstamp.net/api/v2/ohlc/{pair}/"
KRAKEN_OHLC = "https://api.kraken.com/0/public/OHLC"

BITSTAMP_CSV_NAMES = {
    "snx": ["Bitstamp_SNXUSD_1h.csv", "bitstamp_snxusd_1h.csv"],
    "knc": ["Bitstamp_KNCUSD_1h.csv", "bitstamp_kncusd_1h.csv"],
    "chz": ["Bitstamp_CHZUSD_1h.csv", "bitstamp_chzusd_1h.csv"],
}

BITSTAMP_OVERLAY_SLUGS = frozenset({"snx", "knc", "chz"})
ALL_SLUGS = ["fil", "snx", "chz", "zec", "eos", "flow", "knc"]
TABLE = "{slug}_candles_1hr"


def _request_json(url: str, *, timeout: int = 90) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "cil-seed-candles/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_bitstamp_csv(slug: str, search_dirs: list[Path]) -> Path | None:
    for d in search_dirs:
        if not d.is_dir():
            continue
        for nm in BITSTAMP_CSV_NAMES.get(slug, []):
            p = d / nm
            if p.is_file():
                return p
        for p in sorted(d.glob("*.csv")):
            name_u = p.name.upper()
            if "BITSTAMP" in name_u and slug.upper() in name_u:
                return p
    return None


def normalize_column(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def detect_csv_skip_rows(path: Path) -> int:
    """CryptoDataDownload prepends a URL line before the real CSV header."""
    try:
        line0 = path.read_text(encoding="utf-8", errors="replace").splitlines()[0]
    except IndexError:
        return 0
    if line0.strip().lower().startswith("http"):
        return 1
    return 0


def parse_bitstamp_csv(path: Path) -> list[dict[str, Any]]:
    skip = detect_csv_skip_rows(path)
    df = pd.read_csv(path, skiprows=skip)
    df.columns = [normalize_column(str(c)) for c in df.columns]
    ts_col = None
    for c in df.columns:
        if c == "unix" or c.startswith("unix_") or "unix_timestamp" in c:
            ts_col = c
            break
        if c in ("timestamp", "time", "date", "datetime"):
            ts_col = c
            break
    if ts_col is None:
        cand = df.columns[0]
        sample = pd.to_numeric(df[cand].head(5), errors="coerce")
        if sample.notna().all() and sample.iloc[0] > 1e12:
            df["_ts"] = (pd.to_numeric(df[cand], errors="coerce") / 1000).astype("int64")
            ts_col = "_ts"
        elif sample.notna().all() and sample.iloc[0] > 1e9:
            df["_ts"] = pd.to_numeric(df[cand], errors="coerce").astype("int64")
            ts_col = "_ts"
        else:
            raise ValueError(f"Cannot detect timestamp column in {path}. Columns: {list(df.columns)}")

    if ts_col != "_ts":
        v = pd.to_numeric(df[ts_col], errors="coerce")
        mx = float(v.max(skipna=True))
        if mx > 1e12:
            df["_ts"] = (v / 1000).astype("int64")
        else:
            df["_ts"] = v.astype("int64")

    def pick(*names: str) -> str | None:
        for n in names:
            if n in df.columns:
                return n
        return None

    o = pick("open", "o")
    h = pick("high", "h")
    low = pick("low", "l")
    cl = pick("close", "c")
    vol = pick("volume", "vol", "v", "volume_snx", "volume_usd")
    if vol is None:
        vol_candidates = [c for c in df.columns if "volume" in c]
        vol = vol_candidates[0] if vol_candidates else None
    tc = pick("trades_count", "trades", "count", "number_of_trades")

    if not all([o, h, low, cl, vol]):
        raise ValueError(f"Missing OHLCV columns in {path}: {list(df.columns)}")

    rows: list[dict[str, Any]] = []
    for _, r in df.iterrows():
        ts = int(r["_ts"])
        if ts <= 0:
            continue
        tr = 0
        if tc:
            try:
                tr = int(float(r[tc])) if pd.notna(r[tc]) else 0
            except (TypeError, ValueError):
                tr = 0
        rows.append(
            {
                "time_unix": ts,
                "open": float(r[o]),
                "high": float(r[h]),
                "low": float(r[low]),
                "close": float(r[cl]),
                "volume": float(r[vol]),
                "trades_count": tr,
            }
        )
    rows.sort(key=lambda x: x["time_unix"])
    return dedupe_rows(rows)


def dedupe_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}
    for r in rows:
        seen[r["time_unix"]] = r
    return [seen[k] for k in sorted(seen)]


def load_kraken_csv_master(pair_usd: str) -> list[dict[str, Any]] | None:
    p = REPO / "Kraken_OHLCVT" / "master_q4" / f"{pair_usd.upper()}_60.csv"
    if not p.is_file():
        return None
    names = ["time_unix", "open", "high", "low", "close", "volume", "trades"]
    df = pd.read_csv(p, header=None, names=names)
    df["time_unix"] = pd.to_numeric(df["time_unix"], errors="coerce").astype("int64")
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["time_unix", "open", "high", "low", "close", "volume"])
    rows = []
    for _, r in df.iterrows():
        tr_raw = r["trades"]
        try:
            tr = int(float(tr_raw)) if pd.notna(tr_raw) else 0
        except (TypeError, ValueError):
            tr = 0
        rows.append(
            {
                "time_unix": int(r["time_unix"]),
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
                "volume": float(r["volume"]),
                "trades_count": tr,
            }
        )
    return dedupe_rows(rows)


def fetch_kraken_latest_tip(pair: str) -> list[dict[str, Any]]:
    url = f"{KRAKEN_OHLC}?pair={pair}&interval=60&count=720"
    try:
        payload = _request_json(url)
    except urllib.error.HTTPError as e:
        print(f"Kraken HTTP error {pair}: {e}", file=sys.stderr)
        return []
    if payload.get("error"):
        print(f"Kraken error {pair}: {payload['error']}", file=sys.stderr)
        return []
    res = payload.get("result") or {}
    key = next((k for k in res if k != "last"), None)
    if not key:
        return []
    out = []
    for row in res[key]:
        out.append(
            {
                "time_unix": int(row[0]),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": float(row[6]),
                "trades_count": int(row[7]) if len(row) > 7 else 0,
            }
        )
    return out


def fetch_bitstamp_recent(pair_lc: str, *, limit: int = 1000) -> list[dict[str, Any]]:
    url = BITSTAMP_API.format(pair=pair_lc.lower()) + f"?step=3600&limit={int(limit)}"
    try:
        payload = _request_json(url)
    except Exception as e:
        print(f"Bitstamp API error {pair_lc}: {e}", file=sys.stderr)
        return []
    data = (payload.get("data") or {}).get("ohlc") or []
    out: list[dict[str, Any]] = []
    for item in data:
        ts = int(item["timestamp"])
        out.append(
            {
                "time_unix": ts,
                "open": float(item["open"]),
                "high": float(item["high"]),
                "low": float(item["low"]),
                "close": float(item["close"]),
                "volume": float(item["volume"]),
                "trades_count": int(item.get("transactions", 0) or 0),
            }
        )
    return dedupe_rows(out)


def overlay_same_timestamp(overlay: list[dict[str, Any]], base: list[dict[str, Any]]) -> list[dict[str, Any]]:
    m = {r["time_unix"]: r for r in base}
    for r in overlay:
        m[r["time_unix"]] = r
    return [m[k] for k in sorted(m)]


def merge_tip(rows: list[dict[str, Any]], tip: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Later list wins on duplicate timestamps (Kraken REST tip overwrites tail)."""
    m = {r["time_unix"]: r for r in rows}
    for r in tip:
        m[r["time_unix"]] = r
    return [m[k] for k in sorted(m)]


def upsert_batches(sb: Any, table: str, rows: list[dict[str, Any]], *, dry_run: bool) -> int:
    if dry_run:
        print(f"  [dry-run] would upsert {len(rows)} rows -> {table}")
        return len(rows)
    for i in range(0, len(rows), BATCH):
        chunk = rows[i : i + BATCH]
        sb.table(table).upsert(chunk).execute()
    return len(rows)


def gap_report(times: list[int]) -> tuple[bool, int]:
    if len(times) < 2:
        return False, 0
    ts = sorted(times)
    max_miss = 0
    bad = False
    for i in range(1, len(ts)):
        delta = ts[i] - ts[i - 1]
        if delta <= 3600:
            continue
        missing_hours = delta // 3600 - 1
        max_miss = max(max_miss, missing_hours)
        if missing_hours >= 24:
            bad = True
    return bad, max_miss


def fetch_all_time_unix(sb: Any, table: str) -> list[int]:
    out: list[int] = []
    start = 0
    page = 1000
    while True:
        q = (
            sb.table(table)
            .select("time_unix")
            .order("time_unix", desc=False)
            .range(start, start + page - 1)
            .execute()
        )
        rows = q.data or []
        if not rows:
            break
        out.extend(int(r["time_unix"]) for r in rows)
        if len(rows) < page:
            break
        start += page
    return out


def validate_table(sb: Any, slug: str) -> dict[str, Any]:
    tbl = TABLE.format(slug=slug)
    cr = sb.table(tbl).select("*", count="exact").limit(0).execute()
    count = getattr(cr, "count", None)
    if count is None:
        count = len(cr.data or [])

    mn = (
        sb.table(tbl).select("time_unix").order("time_unix", desc=False).limit(1).execute().data
        or []
    )
    mx = (
        sb.table(tbl).select("time_unix").order("time_unix", desc=True).limit(1).execute().data
        or []
    )
    t_min = mn[0]["time_unix"] if mn else None
    t_max = mx[0]["time_unix"] if mx else None

    times: list[int] = []
    if count and count <= 250_000:
        times = fetch_all_time_unix(sb, tbl)
    gaps_bad, max_miss = gap_report(times) if len(times) >= 2 else (False, 0)

    hours_span = None
    if t_min is not None and t_max is not None:
        hours_span = int((int(t_max) - int(t_min)) / 3600) + 1

    status = "READY" if int(count or 0) >= TARGET_MIN_READY else "NEEDS MORE"

    return {
        "asset": slug.upper(),
        "table": tbl,
        "count": int(count or 0),
        "t_min": int(t_min) if t_min is not None else None,
        "t_max": int(t_max) if t_max is not None else None,
        "hours_span": hours_span,
        "gaps_bad": gaps_bad,
        "max_miss_hours": max_miss,
        "status": status,
        "gap_scan": "full" if times else "skipped (large or empty)",
    }


def build_rows_for_slug(
    slug: str,
    search_dirs: list[Path],
) -> tuple[list[dict[str, Any]], str]:
    pair_usd = f"{slug.upper()}USD"
    bits = []

    base = load_kraken_csv_master(pair_usd) or []
    if base:
        bits.append(f"Kraken CSV {len(base)} rows")

    if slug in BITSTAMP_OVERLAY_SLUGS:
        csv_path = find_bitstamp_csv(slug, search_dirs)
        if csv_path:
            b_rows = parse_bitstamp_csv(csv_path)
            base = overlay_same_timestamp(b_rows, base)
            bits.append(f"Bitstamp CSV overlay {csv_path.name} -> {len(base)} rows")

    if not base:
        base = fetch_bitstamp_recent(f"{slug}usd", limit=1000)
        bits.append(f"Bitstamp API fallback {len(base)} rows")

    tip = fetch_kraken_latest_tip(pair_usd)
    if tip:
        bits.append(f"Kraken tip +{len(tip)} rows")

    rows = merge_tip(base, tip)
    return rows, "; ".join(bits) if bits else "empty"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bitstamp-dir", type=str, default="", help="Folder containing Bitstamp CSV exports")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    load_env()
    search_dirs = [
        REPO / "data",
        REPO,
        REPO / "downloads",
        Path.home() / "Downloads",
        Path.home() / "Documents",
    ]
    if args.bitstamp_dir.strip():
        search_dirs.insert(0, Path(args.bitstamp_dir).expanduser())

    sb = None if args.dry_run else supabase_client()

    for slug in ALL_SLUGS:
        tbl = TABLE.format(slug=slug)
        rows, note = build_rows_for_slug(slug, search_dirs)
        print(f"{slug.upper()}: {note}")
        print(f"  -> merged {len(rows)} rows; upsert...")
        if len(rows) < TARGET_MIN_READY:
            print(f"  WARNING: < {TARGET_MIN_READY} rows - NEEDS MORE data sources.", file=sys.stderr)
        upsert_batches(sb, tbl, rows, dry_run=args.dry_run)

    print("\n=== Validation ===\n")
    if args.dry_run:
        print("[dry-run] skip DB validation queries")
        return 0

    summaries = [validate_table(sb, slug) for slug in ALL_SLUGS]

    for s in summaries:
        dmin = pd.Timestamp(s["t_min"], unit="s", tz="UTC") if s["t_min"] else None
        dmax = pd.Timestamp(s["t_max"], unit="s", tz="UTC") if s["t_max"] else None
        gaps = "yes" if s["gaps_bad"] else "no"
        print(
            f"{s['asset']:4} | count={s['count']:6} | earliest={dmin} | latest={dmax} | "
            f"hours_span~{s['hours_span']} | gaps>=24h_missing={gaps} (max_miss_h={s['max_miss_hours']}) | "
            f"{s['gap_scan']} | {s['status']}"
        )

    print("\n| Asset | Rows | Earliest (UTC) | Latest (UTC) | Hours span | Gaps bad | Gap scan | Status |")
    print("|-------|------|----------------|--------------|------------|----------|----------|--------|")
    for s in summaries:
        dmin = pd.Timestamp(s["t_min"], unit="s", tz="UTC") if s["t_min"] else pd.NaT
        dmax = pd.Timestamp(s["t_max"], unit="s", tz="UTC") if s["t_max"] else pd.NaT
        gaps = "yes" if s["gaps_bad"] else "no"
        print(
            f"| {s['asset']} | {s['count']} | {dmin} | {dmax} | {s['hours_span']} | {gaps} | {s['gap_scan']} | {s['status']} |"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
