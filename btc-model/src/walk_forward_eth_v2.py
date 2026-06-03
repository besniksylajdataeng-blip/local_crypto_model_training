"""
Walk-forward validation (ETH/USD, 4h) v2 — funding + OI + SHAP drops (features_v2).

  cd btc-model && python src/walk_forward_eth_v2.py --trials 20
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config import FEE_ROUND_TRIP_PCT, bar_hours_for, normalize_interval
from evaluate import evaluate_model
from features_v2 import engineer_features_v2
from train_eth import compute_signal_threshold_median_abs_pct, load_eth_raw_csv
from train_xgb import _train_quantile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
DEFAULT_SHAP_CSV = RESULTS_DIR / "shap_eth_feature_ranking.csv"
OUT_JSON = RESULTS_DIR / "walk_forward_eth_v2_4h.json"
OUT_CSV = RESULTS_DIR / "walk_forward_eth_v2_4h.csv"

VAL_FRAC_OF_TRAIN_POOL = 0.125
MIN_TRAIN_ROWS = 50
MIN_VAL_ROWS = 50


@dataclass(frozen=True)
class TestWindow:
    label: str
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def _default_half_year_windows() -> List[TestWindow]:
    return [
        TestWindow("2023 H1", pd.Timestamp("2023-01-01", tz="UTC"), pd.Timestamp("2023-07-01", tz="UTC")),
        TestWindow("2023 H2", pd.Timestamp("2023-07-01", tz="UTC"), pd.Timestamp("2024-01-01", tz="UTC")),
        TestWindow("2024 H1", pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2024-07-01", tz="UTC")),
        TestWindow("2024 H2", pd.Timestamp("2024-07-01", tz="UTC"), pd.Timestamp("2025-01-01", tz="UTC")),
        TestWindow("2025 H1", pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2025-07-01", tz="UTC")),
        TestWindow("2025 H2", pd.Timestamp("2025-07-01", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC")),
    ]


def _build_xy(
    csv_path: Optional[Path],
    interval: str,
    funding_csv: Optional[Path],
    oi_csv: Optional[Path],
    shap_csv: Optional[Path],
    drop_bottom: int,
) -> Tuple[pd.DataFrame, np.ndarray, pd.DatetimeIndex]:
    iv = normalize_interval(interval)
    bh = bar_hours_for(iv)
    df = load_eth_raw_csv(csv_path, interval=iv)
    c = df["close"]
    target = (c.shift(-1) / c - 1.0) * 100.0
    fund = pd.read_csv(funding_csv, low_memory=False) if funding_csv and Path(funding_csv).is_file() else None
    oi = pd.read_csv(oi_csv, low_memory=False) if oi_csv and Path(oi_csv).is_file() else None
    sp = Path(shap_csv) if shap_csv else DEFAULT_SHAP_CSV
    X_all, feature_cols = engineer_features_v2(
        df,
        bar_hours=bh,
        funding_df=fund,
        oi_df=oi,
        shap_csv=sp if sp.is_file() else None,
        drop_bottom=drop_bottom,
    )
    valid = target.notna() & np.isfinite(target)
    for col in feature_cols:
        valid &= X_all[col].notna() & np.isfinite(X_all[col])
    X_all = X_all.loc[valid]
    y_all = target.loc[valid].values.astype(np.float64)
    idx = X_all.index
    return X_all, y_all, idx


def _chronological_train_val(
    X_pool: pd.DataFrame,
    y_pool: np.ndarray,
    val_frac: float = VAL_FRAC_OF_TRAIN_POOL,
) -> Tuple[pd.DataFrame, np.ndarray, pd.DataFrame, np.ndarray]:
    n = len(X_pool)
    if n < MIN_TRAIN_ROWS + MIN_VAL_ROWS:
        raise ValueError(f"Train pool too small: n={n}")
    n_val = max(MIN_VAL_ROWS, int(n * val_frac))
    n_train = n - n_val
    if n_train < MIN_TRAIN_ROWS:
        raise ValueError(f"After val split train too small: n_train={n_train}")
    X_tr = X_pool.iloc[:n_train]
    y_tr = y_pool[:n_train]
    X_va = X_pool.iloc[n_train:]
    y_va = y_pool[n_train:]
    return X_tr, y_tr, X_va, y_va


def _mask_time(idx: pd.DatetimeIndex, start: pd.Timestamp, end: pd.Timestamp) -> np.ndarray:
    return (idx >= start) & (idx < end)


def _pf_for_sort(p: Any) -> float:
    try:
        x = float(p)
    except (TypeError, ValueError):
        return float("nan")
    if math.isinf(x) and x > 0:
        return 1e9
    return x


def _verdict(pf: Any) -> str:
    p = _pf_for_sort(pf)
    if not math.isfinite(p):
        return "?"
    return "yes" if p >= 1.0 else "no"


def _configure_stdio_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except (OSError, ValueError, TypeError, AttributeError):
                pass


def _verdict_display(pf: Any) -> str:
    p = _pf_for_sort(pf)
    if not math.isfinite(p):
        return "?"
    sym = "\u2705" if p >= 1.0 else "\u274c"
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        sym.encode(enc)
    except (UnicodeEncodeError, LookupError):
        return "OK" if p >= 1.0 else "NO"
    return sym


def _robust_label(profitable: int, n_done: int) -> str:
    if n_done == 0:
        return "FRAGILE"
    if n_done >= 6:
        return "ROBUST" if profitable >= 4 else "FRAGILE"
    ratio_needed = 4 / 6
    return "ROBUST" if (profitable / n_done) >= ratio_needed else "FRAGILE"


def run_walk_forward(
    csv_path: Optional[Path],
    interval: str,
    n_trials: int,
    windows: Optional[List[TestWindow]] = None,
    funding_csv: Optional[Path] = None,
    oi_csv: Optional[Path] = None,
    shap_csv: Optional[Path] = None,
    drop_bottom: int = 20,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    iv = normalize_interval(interval)
    if iv != "4h":
        raise SystemExit("This script is set up for 4h walk-forward; pass --interval 4h")
    bh = bar_hours_for(iv)
    fee = FEE_ROUND_TRIP_PCT

    fp = funding_csv or (DATA_DIR / "eth_funding_rates.csv")
    op = oi_csv or (DATA_DIR / "eth_open_interest_4h.csv")
    X_all, y_all, idx = _build_xy(csv_path, iv, fp, op, shap_csv, drop_bottom)
    t_min, t_max = idx.min(), idx.max()
    print(f"Data range (cleaned rows): {t_min} .. {t_max}  n={len(X_all)}")

    use_windows = windows or _default_half_year_windows()
    rows_out: List[Dict[str, Any]] = []

    for wi, w in enumerate(use_windows, start=1):
        train_m = idx < w.test_start
        test_m = _mask_time(idx, w.test_start, w.test_end)

        X_test = X_all.loc[test_m]
        y_test = y_all[test_m]
        X_pool = X_all.loc[train_m]
        y_pool = y_all[train_m]

        thr = compute_signal_threshold_median_abs_pct(y_pool)

        rec: Dict[str, Any] = {
            "window": wi,
            "test_period_label": w.label,
            "test_start": w.test_start.isoformat(),
            "test_end": w.test_end.isoformat(),
            "status": "ok",
            "threshold_pct": thr,
        }

        if len(X_test) == 0:
            rec["status"] = "skipped_no_test_rows"
            rows_out.append(rec)
            print(f"Window {wi} {w.label}: SKIP (no test rows in range)")
            continue

        try:
            X_tr, y_tr, X_va, y_va = _chronological_train_val(X_pool, y_pool)
        except ValueError as e:
            rec["status"] = f"skipped_train_pool:{e}"
            rows_out.append(rec)
            print(f"Window {wi} {w.label}: SKIP ({e})")
            continue

        rec["n_train"] = len(X_tr)
        rec["n_val"] = len(X_va)
        rec["n_test"] = len(X_test)

        print(
            f"Window {wi} {w.label}: train={len(X_tr)} val={len(X_va)} test={len(X_test)} "
            f"threshold={thr:.6g}% (median |ret| on pre-test pool) Optuna trials={n_trials}"
        )

        model, _study = _train_quantile(
            X_tr,
            y_tr,
            X_va,
            y_va,
            0.5,
            n_trials,
            low_reg=True,
            sample_weight=None,
            val_threshold=thr,
        )
        pred = model.predict(X_test)
        ev = evaluate_model(
            f"eth_v2_q50_lowreg_wf_w{wi}",
            pred,
            y_test,
            threshold=thr,
            fee=fee,
            horizon=iv,
        )
        rec["evaluation"] = ev
        rows_out.append(rec)

    done = [r for r in rows_out if r.get("status") == "ok" and "evaluation" in r]
    pfs = [_pf_for_sort(r["evaluation"]["profit_factor"]) for r in done]
    profitable = sum(1 for p in pfs if math.isfinite(p) and p >= 1.0)

    worst: Optional[Dict[str, Any]] = None
    if done:
        worst = min(done, key=lambda r: _pf_for_sort(r["evaluation"]["profit_factor"]))

    avg_pf = float(np.nanmean(pfs)) if pfs else float("nan")
    avg_dir = float(
        np.nanmean([r["evaluation"]["dir_acc_trades"] for r in done if math.isfinite(r["evaluation"]["dir_acc_trades"])])
    ) if done else float("nan")
    avg_pnl = float(np.nanmean([r["evaluation"]["total_pnl"] for r in done])) if done else float("nan")
    avg_trades = float(np.nanmean([r["evaluation"]["n_trades"] for r in done])) if done else float("nan")

    summary = {
        "asset": "ETH",
        "feature_set": "v2_funding_oi_shap",
        "interval": iv,
        "bar_hours": bh,
        "fee_pct": fee,
        "threshold_note": "median |next-bar return| on each window's pre-test pool (%%)",
        "optuna_trials_per_window": n_trials,
        "data_index_min": t_min.isoformat(),
        "data_index_max": t_max.isoformat(),
        "windows_attempted": len(use_windows),
        "windows_evaluated": len(done),
        "profitable_pf_ge_1": profitable,
        "avg_profit_factor": avg_pf,
        "avg_dir_acc_trades": avg_dir,
        "avg_total_pnl": avg_pnl,
        "avg_n_trades": avg_trades,
        "robustness_label": _robust_label(profitable, len(done)),
        "worst_window": (
            None
            if worst is None
            else {
                "window": worst["window"],
                "label": worst["test_period_label"],
                "profit_factor": worst["evaluation"]["profit_factor"],
                "total_pnl": worst["evaluation"]["total_pnl"],
                "n_trades": worst["evaluation"]["n_trades"],
                "threshold_pct": worst.get("threshold_pct"),
            }
        ),
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    return rows_out, summary


def _print_table(rows_out: List[Dict[str, Any]], summary: Dict[str, Any]) -> None:
    print("\n" + "=" * 110)
    print(
        f"{'Window':<7} {'Test Period':<12} {'PF':>10} {'Dir Acc':>10} {'PnL %':>12} {'Trades':>8} {'Verdict':>8}"
    )
    print("-" * 110)
    for r in rows_out:
        if r.get("status") != "ok":
            print(f"{r.get('window', ''):<7} {r.get('test_period_label', ''):<12} {'—':>10} {'—':>10} {'—':>12} {'—':>8} {'SKIP':>8}")
            continue
        ev = r["evaluation"]
        pf = ev["profit_factor"]
        pf_s = f"{pf:.4g}" if isinstance(pf, float) and math.isfinite(pf) else str(pf)
        da = ev["dir_acc_trades"]
        da_s = f"{100.0 * da:.2f}%" if isinstance(da, float) and math.isfinite(da) else str(da)
        pnl = ev["total_pnl"]
        pnl_s = f"{pnl:+.4g}" if isinstance(pnl, (float, int)) else str(pnl)
        nt = ev["n_trades"]
        ver = _verdict_display(pf)
        print(f"{r['window']:<7} {r['test_period_label']:<12} {pf_s:>10} {da_s:>10} {pnl_s:>12} {nt:>8} {ver:>8}")

    n_done = summary["windows_evaluated"]
    apf = summary["avg_profit_factor"]
    apf_s = f"{apf:.4g}" if isinstance(apf, float) and math.isfinite(apf) else str(apf)
    adir = summary["avg_dir_acc_trades"]
    adir_s = f"{100.0 * adir:.2f}%" if isinstance(adir, float) and math.isfinite(adir) else str(adir)
    apnl = summary["avg_total_pnl"]
    apnl_s = f"{apnl:+.4g}" if isinstance(apnl, float) and math.isfinite(apnl) else str(apnl)
    atr = summary["avg_n_trades"]
    atr_s = f"{atr:.1f}" if isinstance(atr, float) and math.isfinite(atr) else str(atr)
    avg_ver = _verdict_display(apf if isinstance(apf, float) else float("nan"))
    print("-" * 110)
    print(f"{'AVG':<7} {'All windows':<12} {apf_s:>10} {adir_s:>10} {apnl_s:>12} {atr_s:>8} {avg_ver:>8}")
    print("=" * 110)

    prof = summary["profitable_pf_ge_1"]
    tot = summary["windows_evaluated"]
    print(f"\n{prof} out of {tot} evaluated windows with PF >= 1.0")
    print(f"Average PF (evaluated windows only): {apf_s}")
    if summary.get("worst_window"):
        wv = summary["worst_window"]
        print(
            f"Worst window: #{wv['window']} {wv['label']}  PF={wv['profit_factor']}  "
            f"total_pnl={wv['total_pnl']}  n_trades={wv['n_trades']}"
        )
    print(
        f"Assessment: {summary['robustness_label']}  "
        f"(ROBUST if at least 4 of 6 windows have PF >= 1.0; with fewer evaluated windows, same two-thirds rule.)\n"
    )


def _save_outputs(rows_out: List[Dict[str, Any]], summary: Dict[str, Any]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"summary": summary, "windows": rows_out}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)

    flat: List[Dict[str, Any]] = []
    for r in rows_out:
        row: Dict[str, Any] = {
            "window": r.get("window"),
            "test_period_label": r.get("test_period_label"),
            "test_start": r.get("test_start"),
            "test_end": r.get("test_end"),
            "status": r.get("status"),
            "threshold_pct": r.get("threshold_pct"),
            "n_train": r.get("n_train"),
            "n_val": r.get("n_val"),
            "n_test": r.get("n_test"),
        }
        if r.get("status") == "ok" and "evaluation" in r:
            ev = r["evaluation"]
            for k in (
                "profit_factor",
                "dir_acc_trades",
                "total_pnl",
                "win_rate",
                "n_trades",
                "dir_acc_all",
                "n_samples",
                "compression_ratio",
            ):
                row[k] = ev.get(k)
            row["verdict_pf_ge_1"] = _verdict(ev["profit_factor"])
        flat.append(row)
    pd.DataFrame(flat).to_csv(OUT_CSV, index=False)
    print(f"Saved {OUT_JSON}")
    print(f"Saved {OUT_CSV}")


def main() -> None:
    _configure_stdio_utf8()
    parser = argparse.ArgumentParser(description="Walk-forward q50_lowreg on ETH 4h data (v2 features)")
    parser.add_argument("--interval", type=str, default="4h")
    parser.add_argument("--trials", type=int, default=200, help="Optuna trials per window")
    parser.add_argument("--csv", type=str, default=None)
    parser.add_argument("--funding-csv", type=str, default=None)
    parser.add_argument("--oi-csv", type=str, default=None)
    parser.add_argument("--shap-csv", type=str, default=None)
    parser.add_argument("--drop-bottom", type=int, default=20)
    args = parser.parse_args()

    csv_path = Path(args.csv) if args.csv else None
    rows, summary = run_walk_forward(
        csv_path,
        args.interval,
        args.trials,
        funding_csv=Path(args.funding_csv) if args.funding_csv else None,
        oi_csv=Path(args.oi_csv) if args.oi_csv else None,
        shap_csv=Path(args.shap_csv) if args.shap_csv else None,
        drop_bottom=args.drop_bottom,
    )
    _print_table(rows, summary)
    _save_outputs(rows, summary)


if __name__ == "__main__":
    main()
