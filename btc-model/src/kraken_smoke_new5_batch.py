"""
Smoke test batch for 5 NEW Kraken USD pairs (OP, AAVE, ARB, FIL, FET).

Mirrors kraken_smoke_five_assets_batch.py: q50_lowreg only, 10 Optuna trials,
writes results/xgb_smoke_{ASSET}_4h.json (does not modify train_asset.py).

  cd btc-model && python src/kraken_smoke_new5_batch.py
"""
from __future__ import annotations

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


def run_one(asset: str, csv_rel: str, spot_pair: str, knote: str) -> Tuple[bool, Dict[str, Any]]:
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
    print(out, flush=True)

    n4, thr_s = _parse_train_stdout(out)
    exp_path = RESULTS_DIR / f"xgb_experiments_{tag}_4h.json"
    lowreg: Optional[Dict[str, Any]] = None
    if exp_path.is_file():
        with open(exp_path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            lowreg = _pick_lowreg_row(data)

    pf = float("nan")
    if lowreg and "profit_factor" in lowreg:
        try:
            pf = float(lowreg["profit_factor"])
        except (TypeError, ValueError):
            pass
    signal = bool(math.isfinite(pf) and pf > 1.0)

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
        "signal_candidate_pf_gt_1": signal,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if lowreg and isinstance(lowreg.get("threshold"), (int, float)):
        rec["signal_threshold_pct_from_eval"] = float(lowreg["threshold"])

    smoke_path = RESULTS_DIR / f"xgb_smoke_{tag}_4h.json"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(smoke_path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2, default=str)
    print(f"Saved {smoke_path}", flush=True)
    return proc.returncode == 0 and lowreg is not None, rec


def main() -> None:
    _configure_stdout_utf8()
    specs: List[Tuple[str, str, str, Tuple[str, ...]]] = [
        ("OP",   "OP/USD",   "OPUSD",   ("OPUSD_60.csv",)),
        ("AAVE", "AAVE/USD", "AAVEUSD", ("AAVEUSD_60.csv",)),
        ("ARB",  "ARB/USD",  "ARBUSD",  ("ARBUSD_60.csv",)),
        ("FIL",  "FIL/USD",  "FILUSD",  ("FILUSD_60.csv",)),
        ("FET",  "FET/USD",  "FETUSD (Fetch.ai)",  ("FETUSD_60.csv",)),
    ]

    results: List[Tuple[str, bool, Dict[str, Any]]] = []
    skipped: List[str] = []

    for asset, spot, knote, candidates in specs:
        p = _find_usd_csv(candidates)
        if p is None:
            skipped.append(f"{asset}: no file among {candidates}")
            print(f"SKIP {asset}: no CSV found for {candidates}", flush=True)
            continue
        csv_rel = _rel_from_repo(p)
        ok, rec = run_one(asset, csv_rel, spot, knote)
        results.append((asset, ok, rec))

    print("\n" + "=" * 90)
    print("NEW-5 SMOKE SUMMARY (q50_lowreg, 10 trials, holdout PF > 1.0 => candidate)")
    print("=" * 90)
    no_signal: List[str] = []
    recommended: List[str] = []
    for asset, ok, rec in results:
        if not ok:
            continue
        ev = rec.get("evaluation_q50_lowreg") or {}
        pf = ev.get("profit_factor")
        try:
            pfv = float(pf)
        except (TypeError, ValueError):
            pfv = float("nan")
        if math.isfinite(pfv) and pfv > 1.0:
            recommended.append(asset)
        else:
            no_signal.append(asset)
    print(f"NO SIGNAL (PF <= 1.0 or failed): {', '.join(no_signal) if no_signal else '(none)'}")
    print(f"Recommended for full 200-trial + walk-forward: {', '.join(recommended) if recommended else '(none)'}")
    if skipped:
        print(f"Skipped (missing file): {'; '.join(skipped)}")
    print("=" * 90)


if __name__ == "__main__":
    main()
