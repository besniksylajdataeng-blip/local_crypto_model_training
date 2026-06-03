"""
20-coin smoke + auto walk-forward batch (q50_lowreg, 10 trials per smoke).

For each coin:
  1) Locate {PAIR}_60.csv under Kraken_OHLCVT/master_q4 (then rglob fallback).
  2) Skip if usable 4h bar count < MIN_4H_BARS.
  3) Run train_asset.py --asset {ASSET} --csv {csv} --trials 10 --experiments q50_lowreg
  4) Save results/xgb_smoke_{ASSET}_4h.json with parsed metrics + signal flag.
  5) Print one line: {COIN}: PF=..., DA=..., trades=..., PnL=...  -> SIGNAL/NO SIGNAL
  6) If SIGNAL (per criteria below), kick off walk_forward_asset.py --trials 20.

Signal criteria: PF > 1.0 AND (DA% > 52% OR PnL% > +20%)

Usage:
  cd btc-model
  python src/kraken_smoke_t20_batch.py
  python src/kraken_smoke_t20_batch.py --no-walkforward
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
RESULTS_DIR = PROJECT_ROOT / "results"
SRC = PROJECT_ROOT / "src"

MIN_4H_BARS = 2000  # per-prompt threshold for usable smoke


def _configure_stdout_utf8() -> None:
    reconf = getattr(sys.stdout, "reconfigure", None)
    if callable(reconf):
        try:
            reconf(encoding="utf-8", errors="replace")
        except (OSError, ValueError, TypeError, AttributeError):
            pass


def _find_usd_csv(candidate_names: Tuple[str, ...]) -> Optional[Path]:
    k = REPO_ROOT / "Kraken_OHLCVT"
    for name in candidate_names:
        p = k / "master_q4" / name
        if p.is_file():
            return p.resolve()
    for name in candidate_names:
        if k.is_dir():
            for f in k.rglob(name):
                if f.is_file() and "__MACOSX" not in str(f):
                    return f.resolve()
    return None


def _rel_from_repo(abs_path: Path) -> str:
    try:
        return abs_path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return abs_path.resolve().as_posix()


def _parse_train_stdout(text: str) -> Tuple[str, str]:
    n4 = "-"
    thr = "-"
    m = re.search(r"4h bars after resample:\s*(\d+)", text)
    if m:
        n4 = m.group(1)
    m2 = re.search(
        r"signal threshold \(median \|4h next-bar return\| on train\+val, %%\):\s*([0-9.eE+-]+)",
        text,
    )
    if m2:
        thr = f"{float(m2.group(1)):.12g}"
    return n4, thr


def _pick_lowreg_row(rows: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    for r in rows:
        if str(r.get("name", "")).endswith("q50_lowreg"):
            return r
    return None


def _peek_4h_bar_count(csv_abs: Path) -> int:
    """Cheap line count of the 1h CSV / 4 ~= 4h bar count (good enough for the >=2000 gate)."""
    try:
        n_lines = 0
        with open(csv_abs, "rb") as f:
            for _ in f:
                n_lines += 1
        return n_lines // 4
    except OSError:
        return -1


def run_smoke(asset: str, csv_rel: str, spot_pair: str, knote: str) -> Tuple[bool, Dict[str, Any]]:
    tag = asset.strip().upper()
    cmd = [
        sys.executable,
        str(SRC / "train_asset.py"),
        "--asset", tag,
        "--csv", csv_rel,
        "--trials", "10",
        "--experiments", "q50_lowreg",
    ]
    print("\n>>> " + " ".join(cmd), flush=True)
    proc = subprocess.run(
        cmd,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    # avoid noisy progress bar dump in batch log; print just last 2k chars
    tail = out[-2000:]
    print(tail, flush=True)

    n4, thr_s = _parse_train_stdout(out)
    exp_path = RESULTS_DIR / f"xgb_experiments_{tag}_4h.json"
    lowreg: Optional[Dict[str, Any]] = None
    if exp_path.is_file():
        with open(exp_path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            lowreg = _pick_lowreg_row(data)

    pf = float("nan")
    da = float("nan")
    n_trades = 0
    pnl = float("nan")
    if lowreg:
        try:
            pf = float(lowreg.get("profit_factor"))
        except (TypeError, ValueError):
            pass
        try:
            da = float(lowreg.get("dir_acc_trades"))
        except (TypeError, ValueError):
            pass
        try:
            n_trades = int(lowreg.get("n_trades", 0))
        except (TypeError, ValueError):
            pass
        try:
            pnl = float(lowreg.get("total_pnl"))
        except (TypeError, ValueError):
            pass

    pf_ok = math.isfinite(pf) and pf > 1.0
    da_ok = math.isfinite(da) and da > 0.52
    pnl_ok = math.isfinite(pnl) and pnl > 20.0
    signal = bool(pf_ok and (da_ok or pnl_ok))

    rec: Dict[str, Any] = {
        "asset": tag,
        "spot_pair": spot_pair,
        "kraken_pair_note": knote,
        "csv_used_repo_relative": csv_rel,
        "trials": 10,
        "experiment": "q50_lowreg",
        "fee_round_trip_pct": 0.04,
        "horizon": "4h",
        "bar_hours": 4,
        "n_4h_bars_parsed": n4,
        "signal_threshold_pct_parsed": thr_s,
        "train_subprocess_exit_code": proc.returncode,
        "evaluation_q50_lowreg": lowreg,
        "metrics_summary": {
            "profit_factor": pf,
            "dir_acc_trades": da,
            "n_trades": n_trades,
            "total_pnl": pnl,
            "pf_gt_1": pf_ok,
            "da_gt_52": da_ok,
            "pnl_gt_20": pnl_ok,
            "signal": signal,
        },
        "signal_candidate_pf_and_quality": signal,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if lowreg and isinstance(lowreg.get("threshold"), (int, float)):
        rec["signal_threshold_pct_from_eval"] = float(lowreg["threshold"])

    smoke_path = RESULTS_DIR / f"xgb_smoke_{tag}_4h.json"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(smoke_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2, default=str)

    pf_s = f"{pf:.3f}" if math.isfinite(pf) else "nan"
    da_s = f"{(100.0 * da):.1f}%" if math.isfinite(da) else "nan"
    pnl_s = f"{pnl:+.2f}%" if math.isfinite(pnl) else "nan"
    flag = "SIGNAL" if signal else "NO SIGNAL"
    print(
        f"\n>>> {tag}: PF={pf_s}, DA={da_s}, trades={n_trades}, PnL={pnl_s}, bars(4h)={n4}  -> {flag}",
        flush=True,
    )
    return proc.returncode == 0 and lowreg is not None, rec


def run_walkforward_20t(asset: str, csv_rel: str) -> Tuple[bool, Dict[str, Any]]:
    tag = asset.strip().upper()
    cmd = [
        sys.executable,
        str(SRC / "walk_forward_asset.py"),
        "--asset", tag,
        "--csv", csv_rel,
        "--trials", "20",
        "--experiment", "q50_lowreg",
    ]
    print("\n>>> " + " ".join(cmd), flush=True)
    proc = subprocess.run(
        cmd, cwd=PROJECT_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    print(out[-3000:], flush=True)
    wf_path = RESULTS_DIR / f"walk_forward_{tag}_4h.json"
    rec: Dict[str, Any] = {}
    if wf_path.is_file():
        try:
            with open(wf_path, encoding="utf-8") as f:
                rec = json.load(f)
        except (OSError, json.JSONDecodeError):
            rec = {}
    return proc.returncode == 0, rec


def main() -> None:
    _configure_stdout_utf8()
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-walkforward", action="store_true")
    args = ap.parse_args()

    # (asset, spot, kraken note, candidate filename order)
    specs: List[Tuple[str, str, str, Tuple[str, ...]]] = [
        # Tier 1
        ("TIA",    "TIA/USD",    "TIAUSD (Celestia)",        ("TIAUSD_60.csv",)),
        ("INJ",    "INJ/USD",    "INJUSD (Injective)",       ("INJUSD_60.csv",)),
        ("RENDER", "RENDER/USD", "RENDERUSD (legacy RNDR)",  ("RENDERUSD_60.csv", "RNDRUSD_60.csv")),
        ("STX",    "STX/USD",    "STXUSD (Stacks)",          ("STXUSD_60.csv",)),
        ("SUI",    "SUI/USD",    "SUIUSD (Sui)",             ("SUIUSD_60.csv",)),
        ("SEI",    "SEI/USD",    "SEIUSD (Sei)",             ("SEIUSD_60.csv",)),
        ("PENDLE", "PENDLE/USD", "PENDLEUSD",                ("PENDLEUSD_60.csv",)),
        ("CRV",    "CRV/USD",    "CRVUSD (Curve)",           ("CRVUSD_60.csv",)),
        # Tier 2
        ("SNX",    "SNX/USD",    "SNXUSD (Synthetix)",       ("SNXUSD_60.csv",)),
        ("KAVA",   "KAVA/USD",   "KAVAUSD",                  ("KAVAUSD_60.csv",)),
        ("GRT",    "GRT/USD",    "GRTUSD (The Graph)",       ("GRTUSD_60.csv",)),
        ("IMX",    "IMX/USD",    "IMXUSD (Immutable)",       ("IMXUSD_60.csv",)),
        ("MANA",   "MANA/USD",   "MANAUSD (Decentraland)",   ("MANAUSD_60.csv",)),
        ("SAND",   "SAND/USD",   "SANDUSD (The Sandbox)",    ("SANDUSD_60.csv",)),
        ("ENJ",    "ENJ/USD",    "ENJUSD (Enjin)",           ("ENJUSD_60.csv",)),
        ("CHZ",    "CHZ/USD",    "CHZUSD (Chiliz)",          ("CHZUSD_60.csv",)),
        ("COMP",   "COMP/USD",   "COMPUSD (Compound)",       ("COMPUSD_60.csv",)),
        ("MKR",    "MKR/USD",    "MKRUSD (Maker)",           ("MKRUSD_60.csv",)),
        ("ZEC",    "ZEC/USD",    "ZECUSD (Zcash)",           ("ZECUSD_60.csv",)),
        ("XTZ",    "XTZ/USD",    "XTZUSD (Tezos)",           ("XTZUSD_60.csv", "XXTZZUSD_60.csv")),
    ]

    results: List[Tuple[str, bool, Dict[str, Any]]] = []
    skipped: List[Tuple[str, str]] = []

    for asset, spot, knote, candidates in specs:
        p = _find_usd_csv(candidates)
        if p is None:
            skipped.append((asset, f"no file among {candidates}"))
            print(f"SKIP {asset}: no CSV found for {candidates}", flush=True)
            continue
        # Cheap pre-flight (1h lines/4) to apply the >=2000 4h-bars gate without burning Optuna time
        approx_4h = _peek_4h_bar_count(p)
        if approx_4h < MIN_4H_BARS:
            skipped.append((asset, f"too few 4h bars (~{approx_4h} < {MIN_4H_BARS}) at {p.name}"))
            print(f"SKIP {asset}: ~{approx_4h} 4h bars in {p.name} (need {MIN_4H_BARS})", flush=True)
            continue
        csv_rel = _rel_from_repo(p)
        ok, rec = run_smoke(asset, csv_rel, spot, knote)
        results.append((asset, ok, rec))

    # Summary table
    print("\n" + "=" * 100)
    print("=== 20-COIN SMOKE TEST RESULTS ===")
    print("=" * 100)
    header = f"{'#':<3} {'Coin':<7} {'Bars':>6} {'PF':>8} {'DA%':>7} {'Trades':>7} {'PnL%':>10} {'Signal?':>9}"
    print(header)
    print("-" * 100)
    winners: List[str] = []
    for i, (asset, ok, rec) in enumerate(results, start=1):
        if not ok:
            print(f"{i:<3} {asset:<7} {'-':>6} {'-':>8} {'-':>7} {'-':>7} {'-':>10} {'ERROR':>9}")
            continue
        ms = rec.get("metrics_summary", {})
        pf = ms.get("profit_factor", float("nan"))
        da = ms.get("dir_acc_trades", float("nan"))
        nt = ms.get("n_trades", 0)
        pnl = ms.get("total_pnl", float("nan"))
        sig = ms.get("signal", False)
        if sig:
            winners.append(asset)
        bars = rec.get("n_4h_bars_parsed", "-")
        pf_s = f"{pf:.3f}" if isinstance(pf, float) and math.isfinite(pf) else "-"
        da_s = f"{100.0 * da:.1f}%" if isinstance(da, float) and math.isfinite(da) else "-"
        pnl_s = f"{pnl:+.2f}%" if isinstance(pnl, float) and math.isfinite(pnl) else "-"
        flag = "YES" if sig else "NO"
        print(
            f"{i:<3} {asset:<7} {str(bars):>6} {pf_s:>8} {da_s:>7} {nt:>7} {pnl_s:>10} {flag:>9}"
        )
    print("-" * 100)
    print(f"COINS WITH SIGNAL: {', '.join(winners) if winners else '(none)'}")
    if skipped:
        print("SKIPPED:")
        for a, why in skipped:
            print(f"  - {a}: {why}")
    print("=" * 100)

    # Phase 3: walk-forward on winners
    if args.no_walkforward or not winners:
        return
    print("\n" + "=" * 100)
    print("=== WALK-FORWARD ON SMOKE WINNERS (20 trials/window x 6 windows) ===")
    print("=" * 100)
    for asset in winners:
        rec = next(r for a, _, r in results if a == asset)
        csv_rel = rec["csv_used_repo_relative"]
        ok, wf = run_walkforward_20t(asset, csv_rel)
        if not ok or not wf:
            print(f"{asset}: WF run failed or no JSON written", flush=True)
            continue
        summary = wf.get("summary") if isinstance(wf, dict) else None
        if not isinstance(summary, dict):
            print(f"{asset}: WF JSON missing summary", flush=True)
            continue
        n_robust = summary.get("profitable_pf_ge_1", "?")
        n_done = summary.get("windows_evaluated", "?")
        avg_pf = summary.get("avg_profit_factor")
        avg_pf_s = f"{avg_pf:.3f}" if isinstance(avg_pf, (int, float)) and math.isfinite(float(avg_pf)) else "?"
        verdict = summary.get("robustness_label", "?")
        promote = "PROMOTE" if str(verdict).upper() == "ROBUST" else "DROP"
        print(f"{asset}: {n_robust}/{n_done} ROBUST, avg PF {avg_pf_s} -> {promote}", flush=True)
    print("=" * 100)


if __name__ == "__main__":
    main()
