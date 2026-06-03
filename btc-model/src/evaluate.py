"""
Unified evaluation for next-bar return predictions (direction, PnL, compression).
Horizon is informational (e.g. 1h vs 4h bar); threshold scales with typical move size.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


def evaluate_model(
    name: str,
    predictions: np.ndarray,
    actuals: np.ndarray,
    threshold: float = 0.05,
    fee: float = 0.04,
    horizon: str = "4h",
) -> Dict[str, Any]:
    """
    predictions, actuals: % return for the *next* bar (same units as training target).

    Returns dict with:
      horizon, threshold, fee,
      dir_acc_all, dir_acc_trades, pred_std, compression_ratio, n_trades,
      trade_pct, win_rate, avg_return, total_pnl, profit_factor
    """
    pred = np.asarray(predictions, dtype=np.float64).ravel()
    act = np.asarray(actuals, dtype=np.float64).ravel()
    m = np.isfinite(pred) & np.isfinite(act)
    pred, act = pred[m], act[m]
    n = len(pred)
    if n == 0:
        raise ValueError("No finite samples for evaluation")

    dir_all = (np.sign(pred) == np.sign(act)) | ((pred == 0) & (act == 0))
    dir_acc_all = float(dir_all.mean())

    trade_mask = np.abs(pred) >= threshold
    n_trades = int(trade_mask.sum())
    if n_trades > 0:
        pt = pred[trade_mask]
        at = act[trade_mask]
        dir_tr = np.sign(pt) == np.sign(at)
        dir_acc_trades = float(dir_tr.mean())
        side = np.sign(pt)
        raw_pnl = side * at
        net = raw_pnl - fee
        wins = net > 0
        win_rate = float(wins.mean())
        avg_return = float(net.mean())
        total_pnl = float(net.sum())
        gross_win = net[net > 0].sum() if (net > 0).any() else 0.0
        gross_loss = -net[net < 0].sum() if (net < 0).any() else 0.0
        profit_factor = float(gross_win / gross_loss) if gross_loss > 1e-12 else float("inf")
    else:
        dir_acc_trades = float("nan")
        win_rate = float("nan")
        avg_return = float("nan")
        total_pnl = 0.0
        profit_factor = float("nan")

    pred_std = float(np.std(pred))
    act_std = float(np.std(act))
    compression_ratio = float(act_std / pred_std) if pred_std > 1e-12 else float("inf")

    return {
        "name": name,
        "horizon": horizon,
        "threshold": float(threshold),
        "fee": float(fee),
        "dir_acc_all": dir_acc_all,
        "dir_acc_trades": dir_acc_trades,
        "pred_std": pred_std,
        "actual_std": act_std,
        "compression_ratio": compression_ratio,
        "n_trades": n_trades,
        "trade_pct": n_trades / n,
        "win_rate": win_rate,
        "avg_return": avg_return,
        "total_pnl": total_pnl,
        "profit_factor": profit_factor,
        "n_samples": n,
    }


def compare_models(
    results_list: List[Dict[str, Any]],
    csv_path: Optional[Path] = None,
    verbose: bool = True,
) -> pd.DataFrame:
    """Print comparison table (if verbose) and save CSV."""
    rows = []
    keys = [
        "name",
        "horizon",
        "threshold",
        "fee",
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
    for r in results_list:
        rows.append({k: r.get(k, np.nan) for k in keys})
    df = pd.DataFrame(rows)
    if verbose:
        hz = df["horizon"].dropna().unique()
        hz_note = f"horizon={hz[0]}" if len(hz) == 1 else f"horizons={list(hz)}"
        print("\n" + "=" * 100)
        print(f"Evaluation ({hz_note}, threshold & fee per row)")
        print(df.to_string(index=False, float_format=lambda x: f"{x:.6g}" if isinstance(x, float) else str(x)))
        print("=" * 100 + "\n")
    out = csv_path or Path(__file__).resolve().parents[1] / "results" / "comparison.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    if verbose:
        print(f"Saved {out}")
    return df


def plot_distributions(
    results_dict: Dict[str, Any],
    save_path: Optional[Path] = None,
) -> None:
    """Histograms of predicted vs actual returns (expects 'predictions' and 'actuals' arrays)."""
    pred = np.asarray(results_dict.get("predictions", []), dtype=np.float64).ravel()
    act = np.asarray(results_dict.get("actuals", []), dtype=np.float64).ravel()
    m = np.isfinite(pred) & np.isfinite(act)
    pred, act = pred[m], act[m]
    if len(pred) == 0:
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    sns.histplot(pred, bins=80, kde=True, ax=axes[0], color="steelblue")
    axes[0].set_title("Predicted % return")
    sns.histplot(act, bins=80, kde=True, ax=axes[1], color="darkorange")
    axes[1].set_title("Actual % return")
    plt.tight_layout()
    out = save_path or Path(__file__).resolve().parents[1] / "results" / "distribution_plot.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"Saved {out}")


def _cli_main() -> None:
    from config import FEE_ROUND_TRIP_PCT, default_threshold_for, normalize_interval

    p = argparse.ArgumentParser(description="Run evaluate_model on arrays or sanity-check CLI.")
    p.add_argument("--threshold", type=float, default=None, help="|pred| cutoff for a trade (default: by --interval)")
    p.add_argument("--fee", type=float, default=FEE_ROUND_TRIP_PCT, help="Round-trip fee in %% points")
    p.add_argument("--interval", type=str, default="4h", help="1h or 4h (sets default threshold if --threshold omitted)")
    p.add_argument("--n", type=int, default=5000, help="Synthetic sample count for smoke check")
    args = p.parse_args()
    iv = normalize_interval(args.interval)
    thr = float(args.threshold) if args.threshold is not None else default_threshold_for(iv)
    rng = np.random.default_rng(0)
    pred = rng.normal(0, 0.15, size=args.n)
    act = pred + rng.normal(0, 0.35, size=args.n)
    r = evaluate_model("cli_synthetic", pred, act, threshold=thr, fee=float(args.fee), horizon=iv)
    print(f"horizon={r['horizon']} threshold={r['threshold']}% fee={r['fee']}%")
    for k in ("dir_acc_all", "n_trades", "trade_pct", "profit_factor", "n_samples"):
        print(f"  {k}: {r[k]}")


if __name__ == "__main__":
    _cli_main()
