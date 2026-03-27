"""
Aggregate metrics from results/*.csv and *.json, write comparison.csv, comparison.png, best_model_report.md.
Run after training:  python src/finalize_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"


def _load_json_rows() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    xp = RESULTS_DIR / "xgb_experiments.json"
    if xp.is_file():
        with open(xp, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            rows.extend([x for x in data if isinstance(x, dict) and "name" in x])
    for p in RESULTS_DIR.glob("*.json"):
        if p.name in (
            "ensemble_weights.json",
            "ensemble_meta.json",
            "xgb_two_stage_meta.json",
            "xgb_experiments.json",
        ):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "name" in item:
                        rows.append(item)
            elif isinstance(data, dict) and "name" in data:
                rows.append(data)
        except Exception:
            continue
    return rows


def _load_csvs() -> List[pd.DataFrame]:
    dfs: List[pd.DataFrame] = []
    for p in RESULTS_DIR.glob("*comparison*.csv"):
        try:
            dfs.append(pd.read_csv(p))
        except Exception:
            continue
    for name in ("lstm_eval.csv", "transformer_eval.csv"):
        p = RESULTS_DIR / name
        if p.is_file():
            dfs.append(pd.read_csv(p))
    return dfs


def main() -> None:
    rows = _load_json_rows()
    dfs = _load_csvs()
    for d in dfs:
        rows.extend(d.to_dict("records"))

    if not rows:
        print("No result rows found in results/")
        return

    df = pd.DataFrame(rows)
    if "name" not in df.columns:
        print("No name column in aggregated results")
        return
    df = df.drop_duplicates(subset=["name"], keep="last")
    cols = [
        "name",
        "dir_acc_all",
        "dir_acc_trades",
        "pred_std",
        "compression_ratio",
        "n_trades",
        "trade_pct",
        "win_rate",
        "avg_return",
        "total_pnl",
        "profit_factor",
        "n_samples",
    ]
    for c in cols:
        if c not in df.columns:
            df[c] = np.nan
    df = df[cols].sort_values("profit_factor", ascending=False, na_position="last")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = RESULTS_DIR / "comparison.csv"
    df.to_csv(out_csv, index=False)
    print(f"Wrote {out_csv}")

    # Bar chart of key metrics (top 15 by profit_factor)
    sub = df.head(15).replace([np.inf, -np.inf], np.nan).fillna(0)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    x = np.arange(len(sub))
    axes[0, 0].bar(x, sub["dir_acc_trades"].values)
    axes[0, 0].set_title("Dir acc (trades)")
    axes[0, 0].set_xticks(x)
    axes[0, 0].set_xticklabels(sub["name"].values, rotation=45, ha="right", fontsize=7)

    axes[0, 1].bar(x, sub["profit_factor"].values)
    axes[0, 1].set_title("Profit factor")
    axes[0, 1].set_xticks(x)
    axes[0, 1].set_xticklabels(sub["name"].values, rotation=45, ha="right", fontsize=7)

    axes[1, 0].bar(x, sub["compression_ratio"].clip(upper=30).values)
    axes[1, 0].set_title("Compression ratio (capped 30)")
    axes[1, 0].set_xticks(x)
    axes[1, 0].set_xticklabels(sub["name"].values, rotation=45, ha="right", fontsize=7)

    axes[1, 1].bar(x, sub["pred_std"].values)
    axes[1, 1].set_title("Pred std %")
    axes[1, 1].set_xticks(x)
    axes[1, 1].set_xticklabels(sub["name"].values, rotation=45, ha="right", fontsize=7)

    plt.tight_layout()
    out_png = RESULTS_DIR / "comparison.png"
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Wrote {out_png}")

    # Best model: max composite score
    def score_row(r: pd.Series) -> float:
        pf = r["profit_factor"] if np.isfinite(r["profit_factor"]) and r["profit_factor"] < 100 else 0
        dt = r["dir_acc_trades"] if np.isfinite(r["dir_acc_trades"]) else 0
        comp = r["compression_ratio"] if np.isfinite(r["compression_ratio"]) else 99
        return pf * 1.0 + dt * 0.5 - min(comp, 30) * 0.01

    best_idx = df.apply(score_row, axis=1).idxmax()
    best = df.loc[best_idx]

    report = RESULTS_DIR / "best_model_report.md"
    lines = [
        "# Best model (heuristic ranking)",
        "",
        f"**Selected:** `{best['name']}`",
        "",
        "Metrics:",
        "",
        "| Metric | Value |",
        "|--------|-------|",
    ]
    for c in cols[1:]:
        lines.append(f"| {c} | {best.get(c, 'n/a')} |")
    lines.extend(
        [
            "",
            "_Ranking uses profit factor, directional accuracy on trades, and low compression._",
            "",
            "To register the winning XGBoost JSON model, copy it to `models/best_xgb.json` and run `python src/register_model.py`.",
        ]
    )
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {report}")


if __name__ == "__main__":
    main()
