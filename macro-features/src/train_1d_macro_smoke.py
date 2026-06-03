"""
XGBoost q50 + Optuna smoke test on DOT 1D macro feature matrix (macro-features only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import optuna
import pandas as pd

optuna.logging.set_verbosity(optuna.logging.WARNING)
import xgboost as xgb
from sklearn.metrics import mean_absolute_error

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from _io_util import project_root

FEE_RT = 0.04  # round-trip percent


def _split_idx(n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    i1 = int(0.8 * n)
    i2 = int(0.9 * n)
    return np.arange(0, i1), np.arange(i1, i2), np.arange(i2, n)


def _profit_factor(pnls: np.ndarray) -> float:
    wins = pnls[pnls > 0].sum()
    losses = -pnls[pnls < 0].sum()
    if losses <= 0:
        return float("inf") if wins > 0 else 0.0
    return float(wins / losses)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed (omit for default 0, same as btc-model smoke stability runs)",
    )
    args = ap.parse_args()
    seed = 0 if args.seed is None else int(args.seed)

    root = project_root()
    path = root / "data" / "dot_1d_macro_features.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path}. Run: python src/engineer_macro_features.py")

    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], utc=True)
    df = df.sort_values("date").reset_index(drop=True)

    y = df["next_day_return"].astype(float).values
    X = df.drop(columns=["date", "next_day_return"]).astype(float)
    feature_names = list(X.columns)
    Xv = X.values

    n = len(df)
    tr, va, te = _split_idx(n)
    X_tr, y_tr = Xv[tr], y[tr]
    X_va, y_va = Xv[va], y[va]
    X_te, y_te = Xv[te], y[te]

    abs_y_fit = np.abs(np.concatenate([y_tr, y_va]))
    thr_median_abs_y = float(np.median(abs_y_fit))
    holdout_n = len(te)
    y_va_std = float(np.std(y_va))
    pred_std_floor = max(0.03 * y_va_std, 1e-6)

    def objective(trial: optuna.Trial) -> float:
        params = {
            "objective": "reg:quantileerror",
            "quantile_alpha": 0.5,
            "tree_method": "hist",
            "random_state": seed,
            "max_depth": trial.suggest_int("max_depth", 3, 8),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "n_estimators": trial.suggest_int("n_estimators", 100, 1000),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "min_child_weight": trial.suggest_int("min_child_weight", 1, 10),
            "gamma": trial.suggest_float("gamma", 0.0, 5.0),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.0, 1.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.0, 1.0),
        }
        model = xgb.XGBRegressor(**params)
        model.fit(X_tr, y_tr, eval_set=[(X_va, y_va)], verbose=False)
        pred_va = model.predict(X_va)
        mae = float(mean_absolute_error(y_va, pred_va))
        ps = float(np.std(pred_va))
        # q50 + MAE alone often collapses to ~constant preds; nudge search toward usable |pred| spread
        if ps < pred_std_floor:
            mae += 25.0 * (pred_std_floor - ps)
        return mae

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="minimize", sampler=sampler)
    study.optimize(objective, n_trials=10, show_progress_bar=False)

    best = study.best_trial.params
    final_params = {
        "objective": "reg:quantileerror",
        "quantile_alpha": 0.5,
        "tree_method": "hist",
        "random_state": seed,
        "max_depth": best["max_depth"],
        "learning_rate": best["learning_rate"],
        "n_estimators": best["n_estimators"],
        "subsample": best["subsample"],
        "colsample_bytree": best["colsample_bytree"],
        "min_child_weight": best["min_child_weight"],
        "gamma": best["gamma"],
        "reg_alpha": best["reg_alpha"],
        "reg_lambda": best["reg_lambda"],
    }
    model = xgb.XGBRegressor(**final_params)
    X_fit = np.vstack([X_tr, X_va])
    y_fit = np.concatenate([y_tr, y_va])
    model.fit(X_fit, y_fit, verbose=False)
    pred_fit = model.predict(X_fit)
    # Median |y| gate vs q50 shrinkage: align gate to model scale on train+val only (no test peek).
    # Floor at 40% of median |y| so the gate cannot collapse to near-zero when p95(|pred|) is tiny.
    thr_pred_p95 = float(np.percentile(np.abs(pred_fit), 95))
    thr_tight = float(min(thr_median_abs_y, thr_pred_p95))
    thr_lo = float(0.15 * thr_median_abs_y)
    thr = float(np.clip(thr_tight, thr_lo, thr_median_abs_y))
    pred_te = model.predict(X_te)

    sig = np.abs(pred_te) > thr
    pos = pred_te > 0
    neg = pred_te < 0
    trade_mask = sig & (pos | neg)
    actual = y_te

    pnls: list[float] = []
    hits = 0
    n_trades = int(trade_mask.sum())
    for i in np.where(trade_mask)[0]:
        direction = 1.0 if pred_te[i] > 0 else -1.0
        pnl = direction * float(actual[i]) - FEE_RT
        pnls.append(pnl)
        if np.sign(actual[i]) == np.sign(pred_te[i]) and actual[i] != 0.0:
            hits += 1

    pnla = np.array(pnls, dtype=float) if pnls else np.array([], dtype=float)
    gross_profit = float(pnla[pnla > 0].sum()) if len(pnla) else 0.0
    gross_loss = float(-pnla[pnla < 0].sum()) if len(pnla) else 0.0
    pf_raw = _profit_factor(pnla) if len(pnla) else 0.0
    pf_json: float | None
    if pf_raw == float("inf"):
        pf_json = None
    elif pf_raw != pf_raw:  # NaN
        pf_json = None
    else:
        pf_json = float(pf_raw)
    total_pnl = float(pnla.sum()) if len(pnla) else 0.0
    trade_rate = 100.0 * n_trades / max(len(te), 1)

    out_dir = root / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "xgb_smoke_DOT_1d_macro.json"
    payload = {
        "seed": seed,
        "seed_arg": args.seed,
        "threshold_pct": thr,
        "threshold_median_abs_y_pct": thr_median_abs_y,
        "threshold_pred_abs_p95_trainval_pct": thr_pred_p95,
        "threshold_clip_lo_pct": thr_lo,
        "pred_std_floor_val_y": pred_std_floor,
        "usable_rows": n,
        "holdout_size": holdout_n,
        "n_features": len(feature_names),
        "feature_names": feature_names,
        "best_val_mae": float(study.best_value),
        "best_params": best,
        "test": {
            "profit_factor": pf_json,
            "profit_factor_raw": (
                "inf"
                if len(pnla) and pf_raw == float("inf")
                else (float(pf_raw) if len(pnla) else 0.0)
            ),
            "gross_profit_pct": gross_profit,
            "gross_loss_pct": gross_loss,
            "n_trades": n_trades,
            "trade_rate_pct": trade_rate,
            "total_pnl_pct": total_pnl,
            "hit_rate": float(hits / n_trades) if n_trades else 0.0,
        },
        "fee_round_trip_pct": FEE_RT,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    t = payload["test"]
    pf_show = t["profit_factor"]
    raw_pf = t.get("profit_factor_raw")
    if pf_show is None and (raw_pf == float("inf") or raw_pf == "inf"):
        pf_show_str = "inf"
    elif pf_show is None:
        pf_show_str = "n/a"
    else:
        pf_show_str = f"{float(pf_show):.4f}"
    print(
        f"\nSUMMARY | seed={seed} | PF={pf_show_str} | trades={t['n_trades']} | "
        f"trade_rate={t['trade_rate_pct']:.2f}% | PnL%={t['total_pnl_pct']:.4f} | "
        f"threshold={thr:.4f}% | usable_rows={n} | holdout={holdout_n}\n"
    )


if __name__ == "__main__":
    main()
