"""
Full pipeline runner for 8 viable candidates.
For each coin: 200-trial Optuna optimization -> 200-trial WF -> high-conviction threshold.
Results saved to btc-model/results/viable8_results.json.
"""

import io
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Force UTF-8 output on Windows to avoid cp1252 errors
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "buffer"):
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
os.environ["PYTHONIOENCODING"] = "utf-8"

REPO    = Path(__file__).resolve().parents[2]
SRC     = REPO / "btc-model" / "src"
RESULTS = REPO / "btc-model" / "results"

COINS = [
    ("EOS",   "Kraken_OHLCVT/master_q4/EOSUSD_60.csv"),
    ("DASH",  "Kraken_OHLCVT/master_q4/DASHUSD_60.csv"),
    ("1INCH", "Kraken_OHLCVT/master_q4/1INCHUSD_60.csv"),
    ("PEPE",  "Kraken_OHLCVT/master_q4/PEPEUSD_60.csv"),
    ("FLOW",  "Kraken_OHLCVT/master_q4/FLOWUSD_60.csv"),
    ("FXS",   "Kraken_OHLCVT/master_q4/FXSUSD_60.csv"),
    ("KNC",   "Kraken_OHLCVT/master_q4/KNCUSD_60.csv"),
]

# ALGO already completed: 200t PF=0.966 (degraded from smoke 1.361) -> SHELVED
all_results = {
    "ALGO": {
        "asset": "ALGO", "train_ok": True, "wf_ok": False,
        "holdout_pf": 0.966, "holdout_trades": 206, "holdout_pnl": -9.4,
        "verdict": "SHELVED",
        "note": "200t holdout PF=0.966 < 1.0 (degraded from smoke 1.361). Shelved without WF."
    }
}


def run(cmd, label, timeout=7200):
    t0 = time.time()
    print(f"\n  [{label}] Starting...", flush=True)
    proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, timeout=timeout)
    elapsed = time.time() - t0
    if proc.returncode != 0:
        print(f"  [{label}] ERROR (exit {proc.returncode}) in {elapsed:.0f}s")
        print(f"  STDERR: {proc.stderr[-400:]}")
        return False, proc.stdout + proc.stderr, elapsed
    print(f"  [{label}] Done in {elapsed:.0f}s", flush=True)
    return True, proc.stdout, elapsed


def parse_wf_json(asset):
    """Read walk_forward_{ASSET}_4h.json and return summary dict.
    Supports two layouts:
      - New: {"summary": {...}, "windows": [...]}
      - Old: [{"profit_factor": ...}, ...]
    """
    p = RESULTS / f"walk_forward_{asset}_4h.json"
    if not p.exists():
        return None
    with open(p) as f:
        data = json.load(f)

    # New layout: dict with 'summary' key
    if isinstance(data, dict) and "summary" in data:
        s = data["summary"]
        robust = int(s.get("profitable_pf_ge_1", 0))
        total  = int(s.get("windows_evaluated", s.get("windows_attempted", 6)))
        avg_pf = float(s.get("avg_profit_factor", 0) or 0)
        avg_pnl = float(s.get("avg_total_pnl", 0) or 0)
        ww = s.get("worst_window", {}) or {}
        worst_pf  = float(ww.get("profit_factor", 0) or 0)
        worst_pnl = float(ww.get("total_pnl", 0) or 0)
        return {
            "robust": robust, "total": total, "avg_pf": avg_pf,
            "avg_pnl": avg_pnl, "worst_pf": worst_pf, "worst_pnl": worst_pnl,
            "verdict": (
                "READY"     if robust >= 5 else
                "CANDIDATE" if robust == 4 else
                "SHELVED"
            )
        }

    # Old layout: list of window dicts
    windows = data if isinstance(data, list) else data.get("windows", [])
    if not windows:
        return None
    pfs   = [w.get("profit_factor", 0) for w in windows if w.get("profit_factor") is not None]
    pnls  = [w.get("total_pnl", 0)     for w in windows if w.get("total_pnl")     is not None]
    robust = sum(1 for pf in pfs if pf and pf > 1.0)
    total  = len(pfs)
    avg_pf = sum(pfs) / len(pfs) if pfs else 0
    worst_pf  = min(pfs)  if pfs  else 0
    worst_pnl = min(pnls) if pnls else 0
    return {
        "robust": robust, "total": total, "avg_pf": avg_pf,
        "avg_pnl": 0, "worst_pf": worst_pf, "worst_pnl": worst_pnl,
        "verdict": (
            "READY"     if robust >= 5 else
            "CANDIDATE" if robust == 4 else
            "SHELVED"
        )
    }


def parse_holdout_pf(asset):
    """Read xgb_experiments_{ASSET}_4h.json for holdout PF and trades."""
    p = RESULTS / f"xgb_experiments_{asset}_4h.json"
    if not p.exists():
        return None, None, None
    with open(p) as f:
        data = json.load(f)
    ev = data[0] if isinstance(data, list) and data else {}
    return (
        float(ev.get("profit_factor", 0) or 0),
        int(ev.get("n_trades", 0) or 0),
        float(ev.get("total_pnl", 0) or 0),
    )


def parse_high_conv(asset):
    """Find high-conviction threshold from training log or threshold json."""
    # compute_high_conviction_threshold prints the threshold; check the log
    log = RESULTS / f"high_conviction_{asset}.txt"
    if log.exists():
        txt = log.read_text()
        for line in txt.splitlines():
            if "high" in line.lower() and "%" in line:
                return line.strip()
    # Fallback: check training progress log
    logf = RESULTS / f"training_progress_{asset}.log"
    if logf.exists():
        txt = logf.read_text()
        for line in txt.splitlines():
            if "high_conv" in line.lower() or "high conviction" in line.lower():
                return line.strip()
    return "—"


print(f"\n{'='*80}")
print(f"VIABLE-8 FULL PIPELINE - 200t optimization + 200t WF")
print(f"Start: {datetime.now()}")
print(f"{'='*80}\n")
print(f"NOTE: ALGO already done (SHELVED, 200t PF=0.966). Starting from EOS.\n")

for asset, csv_path in COINS:
    print(f"\n{'='*80}")
    print(f"COIN: {asset}   CSV: {csv_path}")
    print(f"{'='*80}")

    coin_result = {"asset": asset, "start": datetime.now().isoformat()}

    # ── Step 1: 200-trial optimization ──────────────────────────────────────
    ok, out, elapsed = run(
        [sys.executable, str(SRC / "train_asset.py"),
         "--asset", asset, "--csv", csv_path,
         "--trials", "200", "--experiments", "q50_lowreg"],
        f"{asset} 200t train"
    )
    coin_result["train_ok"] = ok
    coin_result["train_elapsed"] = elapsed

    if not ok:
        coin_result["error"] = "train_asset failed"
        all_results[asset] = coin_result
        print(f"  SKIPPING {asset} WF due to training failure.")
        continue

    # Grab holdout PF from JSON
    holdout_pf, holdout_trades, holdout_pnl = parse_holdout_pf(asset)
    coin_result.update({
        "holdout_pf": holdout_pf,
        "holdout_trades": holdout_trades,
        "holdout_pnl": holdout_pnl,
    })
    print(f"  Holdout -> PF={holdout_pf:.3f}  trades={holdout_trades}  PnL={holdout_pnl:+.1f}%")

    # ── Step 2: 200-trial walk-forward ───────────────────────────────────────
    ok, out, elapsed = run(
        [sys.executable, str(SRC / "walk_forward_asset.py"),
         "--asset", asset, "--csv", csv_path,
         "--trials", "200", "--experiment", "q50_lowreg"],
        f"{asset} 200t WF"
    )
    coin_result["wf_ok"] = ok
    coin_result["wf_elapsed"] = elapsed

    if ok:
        wf = parse_wf_json(asset)
        if wf:
            coin_result.update(wf)
            verdict = wf["verdict"]
            print(f"\n  WF RESULT: {wf['robust']}/{wf['total']} ROBUST  avg PF={wf['avg_pf']:.3f}  "
                  f"worst PF={wf['worst_pf']:.3f}  worst PnL={wf['worst_pnl']:+.1f}%")
            print(f"  VERDICT: {verdict}")
        else:
            print(f"  Could not parse WF JSON for {asset}")
            coin_result["verdict"] = "UNKNOWN"
    else:
        coin_result["verdict"] = "ERROR"

    # ── Step 3: high-conviction threshold ───────────────────────────────────
    ok2, out2, elapsed2 = run(
        [sys.executable, str(SRC / "compute_high_conviction_threshold.py"),
         "--asset", asset, "--csv", csv_path,
         "--variant", "q50_lowreg"],
        f"{asset} high-conv threshold"
    )
    # Capture threshold from stdout
    for line in out2.splitlines():
        if "threshold" in line.lower() or "%" in line:
            coin_result["high_conv_line"] = line.strip()
            break

    all_results[asset] = coin_result

    # ── Per-coin summary ─────────────────────────────────────────────────────
    print(f"\n  ┌─ {asset} COMPLETE ─────────────────────────────────────────────")
    print(f"  │  Holdout PF:    {coin_result.get('holdout_pf', '—')}")
    print(f"  │  Holdout trades:{coin_result.get('holdout_trades', '—')}")
    print(f"  │  Holdout PnL:   {coin_result.get('holdout_pnl', '—'):+.1f}%" if isinstance(coin_result.get('holdout_pnl'), float) else f"  │  Holdout PnL:   {coin_result.get('holdout_pnl', '—')}")
    wf_str = f"{coin_result.get('robust','?')}/{coin_result.get('total','?')}" if 'robust' in coin_result else "—"
    print(f"  │  WF score:      {wf_str} ROBUST  avg PF={coin_result.get('avg_pf', 0):.3f}")
    print(f"  │  Verdict:       {coin_result.get('verdict', 'UNKNOWN')}")
    print(f"  └────────────────────────────────────────────────────────────────")

# ── Save results ─────────────────────────────────────────────────────────────
out_path = RESULTS / "viable8_results.json"
with open(out_path, "w") as f:
    json.dump(all_results, f, indent=2, default=str)
print(f"\n[SAVED] Results → {out_path}")

# ── Final summary table ───────────────────────────────────────────────────────
ALL_8 = ["ALGO", "EOS", "DASH", "1INCH", "PEPE", "FLOW", "FXS", "KNC"]

print(f"\n{'='*80}")
print("VIABLE-8 FINAL SUMMARY")
print(f"{'='*80}")
print(f"{'Coin':<8} {'200t PF':>8} {'Trades':>7} {'PnL%':>8} {'WF':>8} {'Avg PF':>7} {'Worst PF':>9} {'Verdict':<12}")
print("-" * 80)
for asset in ALL_8:
    r = all_results.get(asset, {})
    if not r:
        print(f"{asset:<8} {'NOT RUN':>8}")
        continue
    if r.get("verdict") == "SHELVED" and not r.get("wf_ok"):
        pf_str = f"{r.get('holdout_pf', 0):.3f}"
        note = r.get("note", "")[:50]
        print(f"{asset:<8} {pf_str:>8} {r.get('holdout_trades',0):>7}   {r.get('holdout_pnl',0):>+7.1f}%  {'—':>8} {'—':>7} {'—':>9} {r.get('verdict','?'):<12}  ({note})")
        continue
    wf_str = f"{r.get('robust','?')}/{r.get('total','?')}" if 'robust' in r else "—"
    pnl = r.get('holdout_pnl', 0) or 0
    print(
        f"{asset:<8} {r.get('holdout_pf', 0):>8.3f} {r.get('holdout_trades', 0):>7} "
        f"{pnl:>+8.1f}% {wf_str:>8} {r.get('avg_pf', 0):>7.3f} "
        f"{r.get('worst_pf', 0):>9.3f} {r.get('verdict', 'UNKNOWN'):<12}"
    )

ready     = [a for a in ALL_8 if all_results.get(a, {}).get("verdict") == "READY"]
candidate = [a for a in ALL_8 if all_results.get(a, {}).get("verdict") == "CANDIDATE"]
shelved   = [a for a in ALL_8 if all_results.get(a, {}).get("verdict") == "SHELVED"]
errors    = [a for a in ALL_8 if all_results.get(a, {}).get("verdict") in ("ERROR", "UNKNOWN", None) or a not in all_results]

print(f"\nREADY ({len(ready)}):     {', '.join(ready) or '—'}")
print(f"CANDIDATE ({len(candidate)}): {', '.join(candidate) or '—'}")
print(f"SHELVED ({len(shelved)}):   {', '.join(shelved) or '—'}")
print(f"ERRORS ({len(errors)}):    {', '.join(errors) or '—'}")

print(f"\nEnd: {datetime.now()}")
print("AWAITING GREEN LIGHT FOR BORDERLINE BATCH")
