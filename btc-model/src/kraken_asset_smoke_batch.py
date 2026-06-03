"""
Batch smoke: train_asset + optional walk_forward for multiple Kraken USD pairs.

  cd btc-model && python src/kraken_asset_smoke_batch.py
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent

# (display asset, relative path under repo)
SMOKE_JOBS: List[Tuple[str, str]] = [
    ("SHIB", "History/SHIB/SHIBUSD_60.csv"),
    ("MELANIA", "History/MELANIA/MELANIAUSD_60.csv"),
    ("DOGE", "History/DOGE/XDGUSD_60.csv"),
    ("ADA", "History/ADA/ADAUSD_60.csv"),
    ("XRP", "History/XRP/XXRPZUSD_60.csv"),
    ("LINK", "History/LINK/LINKUSD_60.csv"),
    ("DOT", "History/DOT/DOTUSD_60.csv"),
]


def normalize_tag(asset: str) -> str:
    import re

    s = re.sub(r"[^A-Za-z0-9_-]+", "_", asset.strip()).strip("_")
    return s.upper()


def resolve_kraken_csv(rel_posix: str) -> Optional[Path]:
    """Try primary path, then common Kraken_OHLCVT layouts, then filename rglob under repo."""
    rel = Path(rel_posix)
    candidates = [
        REPO_ROOT / rel,
        REPO_ROOT / "Kraken_OHLCVT" / "master_q4" / rel,
        REPO_ROOT / "Kraken_OHLCVT" / rel,
    ]
    for c in candidates:
        if c.is_file():
            return c.resolve()

    fname = rel.name
    kroot = REPO_ROOT / "Kraken_OHLCVT"
    if kroot.is_dir():
        for c in kroot.rglob(fname):
            if c.is_file():
                return c.resolve()

    for c in REPO_ROOT.rglob(fname):
        if c.is_file():
            return c.resolve()

    return None


def rel_csv_arg(abs_path: Path) -> str:
    try:
        return abs_path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return abs_path.resolve().as_posix()


def load_experiment_json(asset: str) -> List[Dict[str, Any]]:
    tag = normalize_tag(asset)
    p = PROJECT_ROOT / "results" / f"xgb_experiments_{tag}_4h.json"
    if not p.is_file():
        return []
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def pf_for_experiment(rows: List[Dict[str, Any]], exp: str) -> float:
    for r in rows:
        name = str(r.get("name", ""))
        if exp == "lowreg" and name.endswith("q50_lowreg"):
            p = r.get("profit_factor")
            try:
                return float(p)
            except (TypeError, ValueError):
                return float("nan")
        if exp == "baseline" and name.endswith("q50_baseline"):
            p = r.get("profit_factor")
            try:
                return float(p)
            except (TypeError, ValueError):
                return float("nan")
    return float("nan")


def threshold_from_json(rows: List[Dict[str, Any]]) -> str:
    for r in rows:
        t = r.get("threshold")
        if t is not None:
            try:
                return f"{float(t):.6g}"
            except (TypeError, ValueError):
                return str(t)
    return "—"


def parse_train_stdout(text: str) -> Tuple[str, str]:
    """4h bar count and threshold from train_asset printed lines."""
    n4 = "—"
    thr = "—"
    m = re.search(r"4h bars after resample:\s*(\d+)", text)
    if m:
        n4 = m.group(1)
    m2 = re.search(
        r"signal threshold \(median \|4h next-bar return\| on train\+val, %%\):\s*([0-9.eE+-]+)",
        text,
    )
    if m2:
        thr = f"{float(m2.group(1)):.6g}"
    return n4, thr


def run_train(asset: str, csv_arg: str, trials: int = 10) -> Tuple[int, str]:
    cmd = [
        sys.executable,
        str(PROJECT_ROOT / "src" / "train_asset.py"),
        "--asset",
        asset,
        "--csv",
        csv_arg,
        "--trials",
        str(trials),
        "--experiments",
        "q50_baseline",
        "q50_lowreg",
    ]
    print("\n>>>", " ".join(cmd), flush=True)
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
    return proc.returncode, out


def run_walk_forward(asset: str, csv_arg: str, trials: int = 20) -> int:
    cmd = [
        sys.executable,
        str(PROJECT_ROOT / "src" / "walk_forward_asset.py"),
        "--asset",
        asset,
        "--csv",
        csv_arg,
        "--trials",
        str(trials),
    ]
    print("\n>>>", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=PROJECT_ROOT)


def _configure_stdout_utf8() -> None:
    reconf = getattr(sys.stdout, "reconfigure", None)
    if callable(reconf):
        try:
            reconf(encoding="utf-8", errors="replace")
        except (OSError, ValueError, TypeError, AttributeError):
            pass


def main() -> None:
    _configure_stdout_utf8()
    print(f"REPO_ROOT={REPO_ROOT}", flush=True)
    found: List[Tuple[str, Path, str]] = []
    missing: List[Tuple[str, str]] = []

    for asset, rel in SMOKE_JOBS:
        p = resolve_kraken_csv(rel)
        if p is None:
            missing.append((asset, rel))
            print(f"MISSING: {asset} — not found ({rel})", flush=True)
        else:
            found.append((asset, p, rel))
            print(f"FOUND:   {asset} — {p}", flush=True)

    rows_summary: List[Dict[str, Any]] = []

    for asset, abs_path, rel in found:
        csv_arg = rel_csv_arg(abs_path)
        rc, tout = run_train(asset, csv_arg, trials=10)
        n4, thr_parsed = parse_train_stdout(tout)
        if rc != 0:
            rows_summary.append(
                {
                    "asset": asset,
                    "n4": n4,
                    "threshold": thr_parsed,
                    "pf_lowreg": "—",
                    "pf_base": "—",
                    "signal": "ERROR",
                    "csv": csv_arg,
                }
            )
            continue

        exp = load_experiment_json(asset)
        pfl = pf_for_experiment(exp, "lowreg")
        pfb = pf_for_experiment(exp, "baseline")
        thr = thr_parsed if thr_parsed != "—" else threshold_from_json(exp)

        sig = "yes" if (isinstance(pfl, float) and math.isfinite(pfl) and pfl >= 1.0) else "no"
        rows_summary.append(
            {
                "asset": asset,
                "n4": n4,
                "threshold": thr,
                "pf_lowreg": pfl,
                "pf_base": pfb,
                "signal": sig,
                "csv": csv_arg,
            }
        )

        if sig == "yes":
            run_walk_forward(asset, csv_arg, trials=20)

    print("\n" + "=" * 100)
    print(
        f"{'Asset':<10} {'4hr Bars':>12} {'Threshold':>14} {'PF (lowreg)':>14} {'PF (baseline)':>16} {'Signal?':>10}"
    )
    print("-" * 100)
    for r in rows_summary:
        pl = r["pf_lowreg"]
        pb = r["pf_base"]
        pls = f"{pl:.4g}" if isinstance(pl, float) and math.isfinite(pl) else str(pl)
        pbs = f"{pb:.4g}" if isinstance(pb, float) and math.isfinite(pb) else str(pb)
        print(
            f"{r['asset']:<10} {str(r['n4']):>12} {str(r['threshold']):>14} {pls:>14} {pbs:>16} {r['signal']:>10}"
        )
    print("=" * 100)
    if missing:
        print("Skipped (file not found):", ", ".join(f"{a} ({r})" for a, r in missing))


if __name__ == "__main__":
    main()
