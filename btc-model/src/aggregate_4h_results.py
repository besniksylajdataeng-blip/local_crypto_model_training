"""
Combine XGB 4h JSON + LSTM/Transformer 4h result JSONs; rank by profit factor; write CSV.
  python src/aggregate_4h_results.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"
OUT_CSV = RESULTS_DIR / "all_models_4h_comparison.csv"


def _pf_sort_key(r: Dict[str, Any]) -> float:
    p = r.get("profit_factor", float("nan"))
    try:
        p = float(p)
    except (TypeError, ValueError):
        return float("-inf")
    if np.isposinf(p):
        return 1e9
    if np.isfinite(p):
        return p
    return float("-inf")


def _load_eval_from_sidecar(path: Path) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    ev = data.get("evaluation")
    if isinstance(ev, dict) and ev.get("name"):
        return [ev]
    return []


def gather_rows() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []

    xgb_p = RESULTS_DIR / "xgb_experiments_4h.json"
    if xgb_p.is_file():
        with open(xgb_p, encoding="utf-8") as f:
            xgb = json.load(f)
        if isinstance(xgb, list):
            rows.extend(x for x in xgb if isinstance(x, dict) and "error" not in x and "dir_acc_all" in x)

    rows.extend(_load_eval_from_sidecar(RESULTS_DIR / "lstm_4h_results.json"))
    rows.extend(_load_eval_from_sidecar(RESULTS_DIR / "transformer_4h_results.json"))

    return rows


def main() -> None:
    rows = gather_rows()
    if not rows:
        print("No evaluation rows found (expected xgb_experiments_4h.json and/or *_4h_results.json).")
        sys.exit(1)

    rows_sorted = sorted(rows, key=_pf_sort_key, reverse=True)
    keys = [
        "name",
        "horizon",
        "threshold",
        "fee",
        "profit_factor",
        "dir_acc_trades",
        "total_pnl",
        "win_rate",
        "n_trades",
        "compression_ratio",
        "dir_acc_all",
        "n_samples",
    ]
    df = pd.DataFrame([{k: r.get(k, np.nan) for k in keys} for r in rows_sorted])
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False)

    print("\n" + "=" * 100)
    print("All 4h models ranked by profit factor (test set, same fee/threshold as recorded per row)")
    print("=" * 100)
    print(df.to_string(index=False, float_format=lambda x: f"{x:.6g}" if isinstance(x, float) else str(x)))
    print("=" * 100)
    best = rows_sorted[0]
    print(
        f"\n** Overall best by PF: {best.get('name')} **  PF={best.get('profit_factor')}  "
        f"dir_acc_trades={best.get('dir_acc_trades')}  total_pnl={best.get('total_pnl')}\n"
    )
    print(f"Saved {OUT_CSV}\n")


if __name__ == "__main__":
    main()
