"""
Multi-timeframe (N-hour bar) XGB q50 low-reg smoke test. Same as train_3d_smoke, generic --hours.

  python src/fetch_nd_candles.py --hours 48
  python src/train_nd_smoke.py --asset DOT --csv data/dot_2d_candles.csv --hours 48 --trials 10
  python src/train_nd_smoke.py --hours 48 --optuna-seed 42
  python src/train_nd_smoke.py --hours 48 --out-tag seed42   # xgb_smoke_DOT_2d_seed42.json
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

DEFAULT_BAR_HOURS = 4
TEST_FRAC = 0.1
VAL_FRAC_OF_ALL = 0.1

# Default csv when --csv omitted
_DEFAULT_CSV: dict[int, str] = {
    24: "data/dot_1d_candles.csv",
    48: "data/dot_2d_candles.csv",
    72: "data/dot_3d_candles.csv",
}


def _hours_to_label(hours: int) -> str:
    m = {24: "1d", 48: "2d", 72: "3d", 12: "12h"}
    if hours in m:
        return m[hours]
    return f"{int(hours)}h"


@dataclass
class SmokeNdMeta:
    asset: str
    horizon: str
    candle_period_hours: int
    bar_hours_for_features: int
    split_note: str
    fee_round_trip_pct: float
    n_candles_raw: int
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


def load_nd_ohlcv_csv(csv_path: Path) -> pd.DataFrame:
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


def build_xy_and_thr(
    df: pd.DataFrame, bar_hours: int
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
    X_all, feature_cols = engineer_features(df, bar_hours=bar_hours)
    valid = target.notna() & np.isfinite(target)
    for col in feature_cols:
        valid &= X_all[col].notna() & np.isfinite(X_all[col])
    X_all = X_all.loc[valid]
    y_all = target.loc[valid].values.astype(np.float64)
    n = len(X_all)
    if n < 100:
        raise ValueError(
            f"Too few rows after cleaning: {n} (need at least 100; try --bar-hours 1)"
        )

    n_test = max(1, int(round(n * TEST_FRAC)))
    n_val = max(1, int(round(n * VAL_FRAC_OF_ALL)))
    n_train = n - n_test - n_val
    if n_train < 50:
        raise ValueError(
            f"Train split too small: n_train={n_train} (n={n}). Try more raw rows or --bar-hours 1."
        )
    y_trainval = y_all[: n_train + n_val]
    thr_pct = compute_signal_threshold_median_abs_pct(y_trainval)
    X_train = X_all.iloc[:n_train]
    y_train = y_all[:n_train]
    X_val = X_all.iloc[n_train : n_train + n_val]
    y_val = y_all[n_train : n_train + n_val]
    X_test = X_all.iloc[n_train + n_val :]
    y_test = y_all[n_train + n_val :]
    return X_train, y_train, X_val, y_val, X_test, y_test, feature_cols, thr_pct, n


def _run_q50_lowreg_nosave(
    name_suffix: str,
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
    optuna_seed: int | None,
    horizon: str,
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
        name_suffix,
        pred,
        y_test,
        threshold=thr,
        fee=fee,
        horizon=horizon,
    )


def _resolve_csv_path(arg_csv: str) -> Path:
    csv_path = Path(arg_csv)
    if not csv_path.is_absolute():
        c_bm = PROJECT_ROOT / arg_csv
        c_repo = REPO_ROOT / arg_csv
        if c_bm.is_file():
            return c_bm
        if c_repo.is_file():
            return c_repo
        return c_bm
    return csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description="N-hour bar (1d/2d/3d/…) XGB q50 low-reg smoke test")
    parser.add_argument("--asset", type=str, default="DOT")
    parser.add_argument(
        "--csv",
        type=str,
        default="",
        help="Candle CSV; default from --hours (e.g. data/dot_2d_candles.csv for 48).",
    )
    parser.add_argument(
        "--hours",
        type=int,
        required=True,
        help="Candle length in hours (24, 48, 72, …); also selects default --csv and output tag.",
    )
    parser.add_argument("--trials", type=int, default=10)
    parser.add_argument("--threshold", type=float, default=None)
    parser.add_argument("--save-model", type=str, default="")
    parser.add_argument("--optuna-seed", type=int, default=None)
    parser.add_argument(
        "--bar-hours",
        type=int,
        default=DEFAULT_BAR_HOURS,
        choices=(1, 4),
    )
    parser.add_argument(
        "--out-tag",
        type=str,
        default="",
        help="If set, append to json/csv: xgb_smoke_DOT_2d_<out-tag>.json (e.g. seed42).",
    )
    args = parser.parse_args()

    hours = int(args.hours)
    hlab = _hours_to_label(hours)
    horizon = hlab  # 1d / 2d / 3d / 48h for evaluate_model

    if not str(args.csv).strip():
        csv_path = _resolve_csv_path(
            str(_DEFAULT_CSV.get(hours, f"data/dot_{hours}h_candles.csv"))
        )
    else:
        csv_path = _resolve_csv_path(args.csv)
    n_trials = int(args.trials)
    fee = float(FEE_ROUND_TRIP_PCT)
    bar_hours = int(args.bar_hours)
    if str(args.out_tag).strip():
        out_tag = str(args.out_tag).strip()
    elif args.optuna_seed is not None:
        out_tag = f"seed{int(args.optuna_seed)}"
    else:
        out_tag = ""

    asset = _normalize_tag(args.asset)
    slug = asset.lower()

    df0 = load_nd_ohlcv_csv(csv_path)
    n_raw = len(df0)
    t0, t1 = df0.index.min(), df0.index.max()
    print(
        f"{asset} OHLCV ({hours}h->{hlab}): {n_raw} rows | [{t0}] - [{t1}]  | will try bar_hours={bar_hours}",
        flush=True,
    )

    used_bh = bar_hours
    try:
        (
            X_train,
            y_train,
            X_val,
            y_val,
            X_test,
            y_test,
            fcols,
            thr_data,
            n_clean,
        ) = build_xy_and_thr(df0, bar_hours)
    except ValueError as e:
        if bar_hours == 4:
            print(
                f"bar_hours=4: {e}\nRetrying with bar_hours=1...",
                flush=True,
            )
            try:
                (
                    X_train,
                    y_train,
                    X_val,
                    y_val,
                    X_test,
                    y_test,
                    fcols,
                    thr_data,
                    n_clean,
                ) = build_xy_and_thr(df0, 1)
                used_bh = 1
            except ValueError as e2:
                print(f"SKIP: {e2}", flush=True)
                raise SystemExit(1) from e2
        else:
            print(f"SKIP: {e}", flush=True)
            raise SystemExit(1) from e

    thr = float(args.threshold) if args.threshold is not None else float(thr_data)
    print(
        f"signal threshold (median |next-bar return| on train+val, %): {thr_data:.8g}"
        + (f"  [overridden to {thr:.8g}]" if args.threshold is not None else ""),
        flush=True,
    )
    print(
        f"split=80/10/10  train={X_train.shape} val={X_val.shape} test={X_test.shape} | "
        f"{len(fcols)} features | bar_hours={used_bh} | trials={n_trials} | eval={thr}% | fee={fee}%",
        flush=True,
    )

    ev_name = f"{slug}_q50_lowreg_{hlab}_smoke"
    save = Path(args.save_model) if str(args.save_model).strip() else None
    if save and not save.is_absolute():
        save = PROJECT_ROOT / save
    t0b = time.perf_counter()
    ev = _run_q50_lowreg_nosave(
        ev_name,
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
        horizon=horizon,
    )
    print(f"Optuna+q50_lowreg done in {time.perf_counter() - t0b:.1f}s", flush=True)

    meta = SmokeNdMeta(
        asset=asset,
        horizon=horizon,
        candle_period_hours=hours,
        bar_hours_for_features=used_bh,
        split_note="80% train / 10% val / 10% test (chronological)",
        fee_round_trip_pct=fee,
        n_candles_raw=n_raw,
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

    suffix = f"_{out_tag}" if out_tag else ""
    out_json = RESULTS_DIR / f"xgb_smoke_{asset}_{hlab}{suffix}.json"
    out_csv = RESULTS_DIR / f"xgb_comparison_{asset}_{hlab}{suffix}.csv"
    payload = {"meta": asdict(meta), "experiments": [ev]}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)
    print(f"Saved {out_json}", flush=True)
    compare_models([ev], out_csv, verbose=True)
    print(f"Saved {out_csv}", flush=True)
    tr = ev.get("trade_pct")
    trn = 100.0 * float(tr) if tr is not None and np.isfinite(tr) else float("nan")
    _pf = ev.get("profit_factor")
    print(
        f"=== SMOKE SUMMARY: PF={_pf} threshold={ev.get('threshold')}% "
        f"n_trades={ev.get('n_trades')} trade_rate%={trn:.2f} total_pnl={ev.get('total_pnl')} "
        f"n_test={ev.get('n_samples')} ===",
        flush=True,
    )


if __name__ == "__main__":
    main()
