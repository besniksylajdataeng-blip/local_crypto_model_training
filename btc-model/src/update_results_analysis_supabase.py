"""
Incremental refresh of documentation/results_analysis.md from Supabase.

- Parses existing trades from the Raw Data markdown table (legacy column layout).
- Fetches high-conviction predictions **strictly after** the latest `prediction_time`
  already present in the Raw Data table (watermark), minimizing queries.
- Optional wall-clock guard: set **RESULTS_MIN_SIGNAL_AGE_HOURS** (default **0**) to skip
  rows whose prediction_time is younger than that many hours (e.g. `24` if you want to wait
  for a full day before documenting). With default 0, rows merge as soon as ≥1 post-window
  hourly candle exists in Supabase; MAE/MFE/TTP/`printed` use whatever candles are loaded
  up to the usual 24h forward window (re-run later for full-window metrics).
- Rewrites the doc header + Executive Summary + Raw Data block; leaves
  \"## Time to Print (TTP) Analysis\" and everything below unchanged (manual refresh).

.env loading: tries repo-root `.env` first, then `.env.txt` (Windows mis-save).

Usage (repo root):
  python btc-model/src/update_results_analysis_supabase.py
"""

from __future__ import annotations

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DOC_MD = REPO_ROOT / "documentation" / "results_analysis.md"

ASSETS_DEPLOYED = ["eth", "sol", "dot", "pol", "fil", "snx", "chz", "zec", "eos", "flow", "knc"]
ASSET_BTC = "btc"

TITLE_RE = re.compile(
    r"^# High-Conviction Predictions Analysis — (\d+) Trades \((\d{4}-\d{2}-\d{2}) .. (\d{4}-\d{2}-\d{2})\)\s*$",
    re.MULTILINE,
)


def load_env_files() -> None:
    from dotenv import load_dotenv

    p = REPO_ROOT / ".env"
    p_txt = REPO_ROOT / ".env.txt"
    if p.is_file():
        load_dotenv(p)
    elif p_txt.is_file():
        load_dotenv(p_txt)
    else:
        load_dotenv(p)


def load_supabase():
    from supabase import create_client

    load_env_files()
    url = (os.getenv("SUPABASE_URL") or "").strip()
    key = (os.getenv("SUPABASE_KEY") or "").strip()
    if not url or not key:
        print(
            "Missing SUPABASE_URL or SUPABASE_KEY.\n"
            f"Create {REPO_ROOT / '.env'} (UTF-8, no .txt extension) with:\n"
            "  SUPABASE_URL=https://YOUR_PROJECT.supabase.co\n"
            "  SUPABASE_KEY=<service_role JWT from Supabase Dashboard → Project Settings → API>\n"
            "If Windows saved `.env.txt`, run: python btc-model/src/normalize_dotenv.py",
            file=sys.stderr,
        )
        sys.exit(1)
    return create_client(url, key)


def legacy_watermark(legacy_rows: list[dict]) -> pd.Timestamp | None:
    """Latest prediction_time already documented (UTC). None if no legacy rows."""
    if not legacy_rows:
        return None
    ts = [pd.to_datetime(r["prediction_time"], utc=True) for r in legacy_rows]
    return max(ts)


def fetch_predictions(
    supabase,
    assets: list[str],
    since: pd.Timestamp | None = None,
) -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    errors: list[str] = []
    since_str = None
    if since is not None:
        since_str = pd.Timestamp(since).isoformat()

    for asset in assets:
        table = f"{asset.lower()}_predictions"
        try:
            q = (
                supabase.table(table)
                .select("*")
                .eq("is_high_conviction", True)
                .order("prediction_time", desc=False)
            )
            if since_str:
                q = q.gt("prediction_time", since_str)
            resp = q.execute()
            for row in resp.data or []:
                row = dict(row)
                row["asset"] = asset.upper()
                rows.append(row)
        except Exception as e:
            errors.append(f"{table}: {e}")
    return rows, errors


def candle_window_start(prediction_time_str: str) -> pd.Timestamp:
    pred_dt = pd.to_datetime(prediction_time_str, utc=True)
    floor_h = pred_dt.floor("1h")
    return floor_h + timedelta(hours=1)


def get_candles_after(supabase, asset: str, prediction_time_str: str, hours: int = 24) -> pd.DataFrame:
    table = f"{asset.lower()}_candles_1hr"
    start_ts = candle_window_start(prediction_time_str)
    end_ts = start_ts + timedelta(hours=hours)

    try:
        start_u = int(start_ts.timestamp())
        end_u = int(end_ts.timestamp())
        resp = (
            supabase.table(table)
            .select("*")
            .gte("time_unix", start_u)
            .lte("time_unix", end_u)
            .order("time_unix", desc=False)
            .execute()
        )
        df = pd.DataFrame(resp.data or [])
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["time_unix"], unit="s", utc=True)
        return df
    except Exception:
        pass

    try:
        start_iso = start_ts.isoformat()
        end_iso = end_ts.isoformat()
        resp = (
            supabase.table(table)
            .select("*")
            .gte("date", start_iso)
            .lte("date", end_iso)
            .order("date", desc=False)
            .execute()
        )
        df = pd.DataFrame(resp.data or [])
        if df.empty:
            return df
        df["timestamp"] = pd.to_datetime(df["date"], utc=True)
        return df
    except Exception:
        return pd.DataFrame()


def calculate_trade_metrics(pred_row: pd.Series, candles_df: pd.DataFrame) -> dict | None:
    if candles_df.empty or len(candles_df) < 1:
        return None
    if pd.isna(pred_row.get("predicted_change_pct")):
        return None

    candles_df = candles_df.sort_values("timestamp").reset_index(drop=True)
    entry_price = float(candles_df.iloc[0]["open"])
    predicted_pct = float(pred_row["predicted_change_pct"])
    direction = "LONG" if predicted_pct > 0 else "SHORT"
    dir_mult = 1 if direction == "LONG" else -1

    target_price = entry_price * (1 + predicted_pct / 100.0)

    if len(candles_df) >= 4:
        price_4hr = float(candles_df.iloc[3]["close"])
        actual_change_pct = (price_4hr - entry_price) / entry_price * 100.0
    else:
        actual_change_pct = None

    if actual_change_pct is not None:
        direction_correct = bool(actual_change_pct * dir_mult > 0)
    else:
        direction_correct = None

    lows = candles_df["low"].astype(float)
    highs = candles_df["high"].astype(float)
    if direction == "LONG":
        mae = float((lows.min() - entry_price) / entry_price * 100.0)
        mfe = float((highs.max() - entry_price) / entry_price * 100.0)
    else:
        mae = float((highs.max() - entry_price) / entry_price * -100.0)
        mfe = float((lows.min() - entry_price) / entry_price * -100.0)

    ttp_hours = None
    for _, candle in candles_df.iterrows():
        ts = candle["timestamp"]
        if direction == "LONG" and float(candle["high"]) >= target_price:
            ttp_hours = (ts - candles_df.iloc[0]["timestamp"]).total_seconds() / 3600.0
            break
        if direction == "SHORT" and float(candle["low"]) <= target_price:
            ttp_hours = (ts - candles_df.iloc[0]["timestamp"]).total_seconds() / 3600.0
            break

    printed = ttp_hours is not None
    sl_survival = mae > -3.0

    pt = pd.to_datetime(pred_row["prediction_time"], utc=True).isoformat()

    return {
        "prediction_time": pt,
        "asset": pred_row["asset"],
        "direction": direction,
        "predicted_pct": predicted_pct,
        "actual_change_pct": actual_change_pct,
        "direction_correct": direction_correct,
        "ttp_hours": round(ttp_hours, 1) if ttp_hours is not None else None,
        "mae_pct": mae,
        "mfe_pct": mfe,
        "printed": printed,
        "sl_3pct_survived": sl_survival,
        "_source": "live",
    }


def infer_year_from_doc(md: str) -> int:
    m = TITLE_RE.search(md)
    if m:
        return int(m.group(2)[:4])
    return datetime.now(timezone.utc).year


def legacy_mmdd_to_iso(mmdd_hhmm: str, year: int) -> str:
    part_date, part_time = mmdd_hhmm.strip().split()
    mo, da = part_date.split("/")
    hh, mi = part_time.split(":")
    dt = datetime(year, int(mo), int(da), int(hh), int(mi), 0, tzinfo=timezone.utc)
    return dt.isoformat()


def strip_md_pct(cell: str) -> float:
    s = cell.strip().replace("**", "").replace("%", "").strip()
    return float(s)


def strip_md_ttp(cell: str) -> float | None:
    s = cell.strip().replace("**", "").strip()
    if not s or s == "—":
        return None
    return float(s)


def parse_legacy_table(md: str, default_year: int) -> list[dict]:
    """Parse '| # | Asset | MM/DD HH:MM | ...' rows from results_analysis.md."""
    out: list[dict] = []
    in_table = False
    for line in md.splitlines():
        if "| # | Asset | Date (UTC)" in line or "| # | Asset | Date (UTC) |" in line:
            in_table = True
            continue
        if in_table and line.startswith("|---"):
            continue
        if in_table and line.startswith("|"):
            cells = [c.strip() for c in line.split("|")]
            cells = [c for c in cells if c != ""]
            if len(cells) < 10:
                continue
            try:
                idx_s, asset, dt_s, direction, pred_s, mae_s, mfe_s, ttp_s, overshoot_s, printed_s = cells[:10]
                int(idx_s)
            except (ValueError, IndexError):
                continue
            pred_pct = strip_md_pct(pred_s)
            mae = strip_md_pct(mae_s)
            mfe = strip_md_pct(mfe_s)
            ttp = strip_md_ttp(ttp_s)
            printed = "✅" in printed_s or "yes" in printed_s.lower() or "YES" in printed_s
            iso = legacy_mmdd_to_iso(dt_s, default_year)
            # Overshoot cell like "9.8x" — informational only
            out.append(
                {
                    "prediction_time": iso,
                    "asset": asset.upper(),
                    "direction": direction,
                    "predicted_pct": pred_pct,
                    "actual_change_pct": None,
                    "direction_correct": None,
                    "ttp_hours": ttp,
                    "mae_pct": mae,
                    "mfe_pct": mfe,
                    "printed": printed,
                    "sl_3pct_survived": mae > -3.0,
                    "_source": "legacy_md",
                }
            )
        elif in_table and not line.startswith("|"):
            break
    return out


def row_key(r: dict) -> tuple[str, str]:
    ts = pd.to_datetime(r["prediction_time"], utc=True).strftime("%Y-%m-%dT%H:%M:%S")
    return (r["asset"].upper(), ts)


def merge_legacy_and_live(legacy: list[dict], live: list[dict]) -> pd.DataFrame:
    by_key: dict[tuple[str, str], dict] = {}
    for r in legacy:
        by_key[row_key(r)] = r
    for r in live:
        by_key[row_key(r)] = r
    rows = sorted(by_key.values(), key=lambda x: x["prediction_time"])
    return pd.DataFrame(rows)


def scenario_a_bankroll(df: pd.DataFrame) -> float:
    fee = 0.0004
    br = 1000.0
    sub = df[(df["asset"] != "BTC") & df["actual_change_pct"].notna()].sort_values("prediction_time")
    for _, row in sub.iterrows():
        actual = float(row["actual_change_pct"])
        lev_ret_pct = (-actual * 10) if row["direction"] == "SHORT" else (actual * 10)
        br *= 1.0 + lev_ret_pct / 100.0 - fee
    return br


def scenario_b_bankroll(df: pd.DataFrame) -> float:
    fee = 0.0004
    br = 1000.0
    sub = df[(df["asset"] != "BTC") & df["printed"]].sort_values("prediction_time")
    for _, row in sub.iterrows():
        lev_ret_pct = abs(float(row["predicted_pct"])) * 10.0
        br *= 1.0 + lev_ret_pct / 100.0 - fee
    return br


def fmt_display_date(iso_ts: str) -> str:
    dt = pd.to_datetime(iso_ts, utc=True)
    return dt.strftime("%m/%d %H:%M")


def overshoot_str(row: pd.Series) -> str:
    ap = abs(float(row["predicted_pct"]))
    if ap < 1e-9:
        return "—"
    return f"{abs(float(row['mfe_pct'])) / ap:.1f}x"


def build_autogen_top(df: pd.DataFrame, n_new: int) -> str:
    df = df.sort_values("prediction_time").reset_index(drop=True)
    n = len(df)
    dates = pd.to_datetime(df["prediction_time"], utc=True)
    d0 = dates.min().strftime("%Y-%m-%d")
    d1 = dates.max().strftime("%Y-%m-%d")

    printed = int(df["printed"].sum())
    print_rate = printed / n * 100 if n else 0.0
    non_btc = df[df["asset"] != "BTC"]
    dc_non_btc = non_btc["direction_correct"].dropna()
    dir_acc_nb = float(dc_non_btc.mean() * 100) if len(dc_non_btc) else float("nan")
    dir_acc_note = (
        f"{dir_acc_nb:.2f}% ({int(dc_non_btc.sum())}/{len(dc_non_btc)} non-BTC with 4hr actual)"
        if len(dc_non_btc)
        else "N/A (legacy rows lack 4hr actual — refresh candles or keep narrative)"
    )

    sl_surv = int(df["sl_3pct_survived"].sum())
    sl_rate = sl_surv / n * 100 if n else 0.0
    median_ttp = float(df.loc[df["printed"], "ttp_hours"].median()) if printed else float("nan")
    mean_mae = float(df["mae_pct"].mean())
    mean_mfe = float(df["mfe_pct"].mean())

    br_a = scenario_a_bankroll(df)
    br_b = scenario_b_bankroll(df)
    n_a = len(df[(df["asset"] != "BTC") & df["actual_change_pct"].notna()])
    pct_a = (br_a / 1000.0 - 1.0) * 100 if n_a else float("nan")
    pct_b = (br_b / 1000.0 - 1.0) * 100

    lines = []
    lines.append(f"# High-Conviction Predictions Analysis — {n} Trades ({d0} .. {d1})")
    lines.append("")
    lines.append(
        f"> **Doc refresh:** {datetime.now(timezone.utc).strftime('%Y-%m-%d')} (Supabase incremental) · "
        f"**Data window:** {d0} → {d1} · **Sections below \"Time to Print\" are not auto-updated.**"
    )
    lines.append(
        "> **Related docs:** [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) · "
        "[`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) · [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md)"
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(
        f"**{n} total high-conviction predictions** in the raw table below. "
        f"Print rate **{printed}/{n} = {print_rate:.2f}%**. "
        f"Non-BTC 4hr direction (where computed): **{dir_acc_note}**. "
        f"-3% SL survival (from MAE): **{sl_surv}/{n} = {sl_rate:.2f}%**. "
        f"Median TTP (printed): **{median_ttp:.1f} hrs**. Mean MAE **{mean_mae:.2f}%**, mean MFE **{mean_mfe:.2f}%**."
    )
    if n_new > 0:
        lines.append(f"\n**Incremental refresh:** added **{n_new}** trade(s) from Supabase with live candle metrics.")
    lines.append("")
    if n_a > 0:
        lines.append(
            f"**Scenario A (10x, close at 4hr, non-BTC only, rows with actual):** "
            f"${1000:,.0f} → ${br_a:,.2f} (**{pct_a:+.2f}%**) on **{n_a}** trades (after 0.04% fee/step)."
        )
    lines.append(
        f"**Scenario B (10x, TP at |predicted|, printed only, non-BTC):** "
        f"${1000:,.0f} → ${br_b:,.2f} (**{pct_b:+.2f}%**) on **{len(df[(df['asset'] != 'BTC') & df['printed']])}** trades."
    )
    lines.append("")
    lines.append(
        "**Note:** Older rows parsed from this file do not include `actual_change_pct` until you re-run a full "
        "backfill; Scenario A uses only rows fetched live from Supabase."
    )
    lines.append("")
    lines.append(
        "**Note:** This file documents the legacy `50/50 Scale-Out` narrative below. "
        "Deployed strategy: [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md)."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Raw Data — All High-Conviction Predictions")
    lines.append("")
    lines.append(
        "Supabase: `_predictions` tables, `is_high_conviction = TRUE`. "
        "MAE/MFE/TTP from 1hr candles (24hr window). Incremental rows computed by "
        "`btc-model/src/update_results_analysis_supabase.py`."
    )
    lines.append("")
    lines.append(
        "| # | Asset | Date (UTC) | Dir | Predicted % | MAE | MFE | TTP (hrs) | Overshoot | Printed |"
    )
    lines.append("|---|-------|------------|-----|-------------|-----|-----|-----------|-----------|---------|")
    for i, row in df.iterrows():
        mae_cell = f"**{row['mae_pct']:.2f}%**" if row["mae_pct"] <= -3.0 else f"{row['mae_pct']:.2f}%"
        ttp_cell = f"**{row['ttp_hours']:.1f}**" if pd.notna(row["ttp_hours"]) else "—"
        printed_cell = "✅" if row["printed"] else "❌"
        dt_disp = fmt_display_date(str(row["prediction_time"]))
        os_val = overshoot_str(row)
        lines.append(
            f"| {i + 1} | {row['asset']} | {dt_disp} | {row['direction']} | {row['predicted_pct']:+.2f}% | "
            f"{mae_cell} | {row['mfe_pct']:+.2f}% | {ttp_cell} | {os_val} | {printed_cell} |"
        )
    lines.append("")
    lines.append(f"**Print rate: {printed}/{n} = {print_rate:.2f}%**")
    lines.append(f"**Median TTP: {median_ttp:.1f} hours**")
    lines.append("")
    lines.append(
        "> **⚠️** Rows with MAE ≤ −3% exceeded the -3% SL heuristic on path; see MAE section below."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def splice_preserving_tail(full_md: str, new_top: str) -> str:
    marker = "## Time to Print (TTP) Analysis"
    idx = full_md.find(marker)
    if idx == -1:
        return new_top + "\n\n" + full_md
    return new_top.rstrip() + "\n\n" + full_md[idx:]


def main() -> None:
    now = datetime.now(timezone.utc)
    if not DOC_MD.is_file():
        print(f"Missing {DOC_MD}", file=sys.stderr)
        sys.exit(1)

    md_old = DOC_MD.read_text(encoding="utf-8")
    year = infer_year_from_doc(md_old)
    legacy_rows = parse_legacy_table(md_old, year)
    legacy_keys = {row_key(r) for r in legacy_rows}
    watermark = legacy_watermark(legacy_rows)

    supabase = load_supabase()
    assets = [ASSET_BTC] + ASSETS_DEPLOYED
    preds, fetch_errors = fetch_predictions(supabase, assets, since=watermark)

    live_rows: list[dict] = []
    skipped_young = 0
    skipped_bad = 0
    skipped_known = 0
    try:
        min_age_h = float(os.getenv("RESULTS_MIN_SIGNAL_AGE_HOURS", "0"))
    except ValueError:
        min_age_h = 0.0

    if fetch_errors and not preds:
        for err in fetch_errors[:5]:
            print(err, file=sys.stderr)
        if len(fetch_errors) > 5:
            print(f"... and {len(fetch_errors) - 5} more table errors", file=sys.stderr)

    if preds:
        df_preds = pd.DataFrame(preds)
        df_preds["prediction_time"] = df_preds["prediction_time"].astype(str)
        df_preds["_ts"] = pd.to_datetime(df_preds["prediction_time"], utc=True)
        df_preds = df_preds.sort_values("_ts")

        for _, pred in df_preds.iterrows():
            pt = pred["_ts"].to_pydatetime()
            if pt.tzinfo is None:
                pt = pt.replace(tzinfo=timezone.utc)
            iso_norm = pt.strftime("%Y-%m-%dT%H:%M:%S")
            k = (pred["asset"].upper(), iso_norm)

            if k in legacy_keys:
                skipped_known += 1
                continue

            # Strictly after watermark is already enforced by Supabase query when watermark set;
            # legacy_keys catches duplicates / same-second edge cases.

            if min_age_h > 0 and (now - pt) < timedelta(hours=min_age_h):
                skipped_young += 1
                continue

            candles = get_candles_after(supabase, pred["asset"], pred["prediction_time"], hours=24)
            m = calculate_trade_metrics(pred, candles)
            if m:
                live_rows.append(m)
                legacy_keys.add(row_key(m))
            else:
                skipped_bad += 1
    else:
        print(
            "No rows returned from Supabase (nothing newer than doc watermark, missing tables, "
            "or API access). Rebuilding header + Raw Data from legacy markdown only.",
            file=sys.stderr,
        )

    n_new = len(live_rows)
    print(f"Legacy rows in doc: {len(legacy_rows)}")
    if watermark is not None:
        print(f"Watermark (latest prediction_time in doc): {watermark.isoformat()}")
    else:
        print("Watermark: none — doc had no parsable legacy rows; fetching full HC history per asset.")

    print(f"Candidates after watermark (from Supabase): {len(preds)}")
    print(f"New live rows merged (metrics computed): {n_new}")
    age_note = f"min_signal_age_h={min_age_h:g}h" if min_age_h > 0 else "min_signal_age off"
    print(
        f"Skipped: already in doc={skipped_known}, below min signal age ({age_note})={skipped_young}, "
        f"no candles/metrics={skipped_bad}"
    )

    merged_df = merge_legacy_and_live(legacy_rows, live_rows)
    if merged_df.empty:
        print("No rows after merge.")
        sys.exit(1)

    new_top = build_autogen_top(merged_df, n_new)
    out = splice_preserving_tail(md_old, new_top)
    DOC_MD.write_text(out, encoding="utf-8")
    print(f"Updated {DOC_MD} (total trades in header/table: {len(merged_df)})")


if __name__ == "__main__":
    main()
