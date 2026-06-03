"""
One-off weekly timeframe smoke test (e.g. DOT): next-week return target, horizon "1w",
bar_hours=4 for engineer_features (same window scaling as 4h training so all 75 features
are finite on ~300 weekly rows; each CSV row is still one week).
Does not write production model JSONs under models/ (smoke only; optional --save-model).

  cd btc-model
  python src/fetch_weekly_candles.py
  python src/train_weekly_smoke.py --asset DOT --csv data/dot_weekly_candles.csv --trials 10
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config import FEE_ROUND_TRIP_PCT
from evaluate import compare_models, evaluate_model
from features import engineer_features
from train_xgb import _train_quantile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
RESULTS_DIR = PROJECT_ROOT / "results"
MODELS_DIR = PROJECT_ROOT / "models"
# Use the same bar_hours scaling as 4h training so _p(720,·) and other windows are finite on ~300 rows.
# Index is still one row per *week*; 4h-style scaling maps wall-clock "hours" in feature names to ~bar counts
# without requiring 720 *weekly* raw inputs for the 1h-based notebook (which would need years of *bars* > 10k).
BAR_HOURS_FOR_FEATURES = 4
HORIZON = "1w"


@dataclass
class SmokeMeta:
    asset: str
    horizon: str
    bar_hours_for_features: int
    fee_round_trip_pct: float
    n_weekly_bars_raw: int
    n_rows_after_feature_clean: int
    n_train: int
    n_val: int
    n_test: int
    n_features: int
    threshold_median_abs_trainval_pct: float
    eval_threshold_pct: float
    csv_path: str
    generated_at_utc: str
    n_trials: int
    optuna_experiment: str
    optuna_seed: int | None


def _normalize_tag(asset: str) -> str:
    return asset.strip().upper() or "ASSET"


def load_weekly_ohlcv_csv(csv_path: Path) -> pd.DataFrame:
    """Header CSV: date, open, high, low, close, volume (from fetch_weekly_candles output)."""
    p = Path(csv_path)
    if not p.is_file():
        raise FileNotFoundError(f"CSV not found: {p}")
    df = pd.read_csv(p)
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "date" not in df.columns:
        raise ValueError("Expected a 'date' column")
    df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").set_index("date")
    for c in ("open", "high", "low", "close", "volume"):
        if c not in df.columns:
            raise ValueError(f"Missing column {c}")
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close", "volume"])
    df["volume_btc"] = df["volume"]
    df["volume_usdt"] = df["close"] * df["volume_btc"]
    return df.drop(columns=["volume"])


def compute_signal_threshold_median_abs_pct(y_trainval: np.ndarray) -> float:
    y = np.asarray(y_trainval, dtype=np.float64).ravel()
    y = y[np.isfinite(y)]
    if len(y) == 0:
        raise ValueError("No finite returns for threshold")
    return float(np.median(np.abs(y)))


def build_weekly_xy_and_thr(
    df: pd.DataFrame, test_frac: float = 0.2, val_frac_of_train: float = 0.125
) -> Tuple[
    pd.DataFrame,
    np.ndarray,
    pd.DataFrame,
    np.ndarray,
    pd.DataFrame,
    np.ndarray,
    List[str],
    float,
    int,
]:
    c = df["close"]
    target = (c.shift(-1) / c - 1.0) * 100.0
    bh = BAR_HOURS_FOR_FEATURES
    X_all, feature_cols = engineer_features(df, bar_hours=bh)
    valid = target.notna() & np.isfinite(target)
    for col in feature_cols:
        valid &= X_all[col].notna() & np.isfinite(X_all[col])
    X_all = X_all.loc[valid]
    y_all = target.loc[valid].values.astype(np.float64)
    n = len(X_all)
    if n < 80:
        raise ValueError(f"Too few rows after cleaning: {n} (need at least 80 for weekly smoke)")

    n_test = max(1, int(n * test_frac))
    train_pool_end = n - n_test
    if train_pool_end < 40:
        raise ValueError("Train+val pool too small; reduce test_frac.")
    n_val = max(10, int(train_pool_end * val_frac_of_train))
    n_train = train_pool_end - n_val
    if n_train < 30:
        raise ValueError("Train split too small for weekly data.")

    y_trainval = y_all[:train_pool_end]
    thr_pct = compute_signal_threshold_median_abs_pct(y_trainval)
    X_train = X_all.iloc[:n_train]
    y_train = y_all[:n_train]
    X_val = X_all.iloc[n_train:train_pool_end]
    y_val = y_all[n_train:train_pool_end]
    X_test = X_all.iloc[train_pool_end:]
    y_test = y_all[train_pool_end:]
    return X_train, y_train, X_val, y_val, X_test, y_test, feature_cols, thr_pct, n


def _run_q50_lowreg_nosave(
    model_slug: str,
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_val: pd.DataFrame,
    y_val: np.ndarray,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    n_trials: int,
    thr: float,
    fee: float,
    save_path: Path | None,
    optuna_seed: int | None = None,
) -> Dict[str, Any]:
    model, _ = _train_quantile(
        X_train,
        y_train,
        X_val,
        y_val,
        0.5,
        n_trials,
        low_reg=True,
        val_threshold=thr,
        optuna_seed=optuna_seed,
    )
    pred = model.predict(X_test)
    if save_path is not None:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        model.save_model(str(save_path))
    return evaluate_model(
        f"{model_slug}_q50_lowreg_1w_smoke",
        pred,
        y_test,
        threshold=thr,
        fee=fee,
        horizon=HORIZON,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Weekly bar smoke test (XGB q50 low-reg, no walk-forward).")
    parser.add_argument("--asset", type=str, default="DOT")
    parser.add_argument(
        "--csv",
        type=str,
        default=str(PROJECT_ROOT / "data" / "dot_weekly_candles.csv"),
    )
    parser.add_argument("--trials", type=int, default=10)
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Override |pred| trade threshold (%%). Default: median |next-bar return| on train+val.",
    )
    parser.add_argument(
        "--save-model",
        type=str,
        default="",
        help="Optional path to save the trained booster JSON (e.g. models/dot_q50_lowreg_1w_smoke.json)",
    )
    parser.add_argument(
        "--optuna-seed",
        type=int,
        default=None,
        help="Optuna TPE sampler seed (reproducible runs). Default: unseeded.",
    )
    args = parser.parse_args()

    asset = _normalize_tag(args.asset)
    slug = asset.lower()
    csv_path = Path(args.csv)
    if not csv_path.is_absolute():
        c_bm = PROJECT_ROOT / args.csv
        c_repo = REPO_ROOT / args.csv
        if c_bm.is_file():
            csv_path = c_bm
        elif c_repo.is_file():
            csv_path = c_repo
        else:
            csv_path = c_bm
    n_trials = int(args.trials)
    fee = float(FEE_ROUND_TRIP_PCT)

    df0 = load_weekly_ohlcv_csv(csv_path)
    n_raw = len(df0)
    t0, t1 = df0.index.min(), df0.index.max()
    print(
        f"{asset} weekly OHLCV loaded: {n_raw} rows | [{t0}] - [{t1}]  | "
        f"features use bar_hours={BAR_HOURS_FOR_FEATURES} (same scaling as 4h training; one row=1 week)",
        flush=True,
    )

    try:
        X_train, y_train, X_val, y_val, X_test, y_test, fcols, thr_data, n_clean = build_weekly_xy_and_thr(df0)
    except ValueError as e:
        print(f"SKIP: {e}", flush=True)
        raise SystemExit(1) from e

    thr = float(args.threshold) if args.threshold is not None else float(thr_data)
    print(
        f"signal threshold (median |next-week return| on train+val, %): {thr_data:.8g}"
        + (f"  [overridden to {thr:.8g}]" if args.threshold is not None else ""),
        flush=True,
    )
    print(
        f"train={X_train.shape} val={X_val.shape} test={X_test.shape} | {len(fcols)} features | "
        f"trials={n_trials} | eval_threshold={thr}% | fee={fee}%",
        flush=True,
    )

    save = Path(args.save_model) if str(args.save_model).strip() else None
    if save and not save.is_absolute():
        save = PROJECT_ROOT / save
    t0b = time.perf_counter()
    ev = _run_q50_lowreg_nosave(
        slug,
        X_train,
        y_train,
        X_val,
        y_val,
        X_test,
        y_test,
        n_trials,
        thr,
        fee,
        save,
        optuna_seed=args.optuna_seed,
    )
    print(f"Optuna+q50_lowreg done in {time.perf_counter() - t0b:.1f}s", flush=True)

    meta = SmokeMeta(
        asset=asset,
        horizon=HORIZON,
        bar_hours_for_features=BAR_HOURS_FOR_FEATURES,
        fee_round_trip_pct=fee,
        n_weekly_bars_raw=n_raw,
        n_rows_after_feature_clean=n_clean,
        n_train=X_train.shape[0],
        n_val=X_val.shape[0],
        n_test=X_test.shape[0],
        n_features=len(fcols),
        threshold_median_abs_trainval_pct=float(thr_data),
        eval_threshold_pct=float(thr),
        csv_path=str(csv_path),
        generated_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        n_trials=n_trials,
        optuna_experiment="q50_lowreg",
        optuna_seed=args.optuna_seed,
    )

    out_json = RESULTS_DIR / f"xgb_smoke_{asset}_1w.json"
    out_csv = RESULTS_DIR / f"xgb_comparison_{asset}_1w.csv"
    payload = {
        "meta": asdict(meta),
        "experiments": [ev],
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)
    print(f"Saved {out_json}", flush=True)
    compare_models([ev], out_csv, verbose=True)
    print(f"Saved {out_csv}", flush=True)
    _pf = ev.get("profit_factor")
    print(
        f"=== SMOKE SUMMARY: PF={_pf} threshold={ev.get('threshold')}% "
        f"n_trades={ev.get('n_trades')} trade_pct={ev.get('trade_pct')} "
        f"total_pnl={ev.get('total_pnl')} n_samples={ev.get('n_samples')} ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
