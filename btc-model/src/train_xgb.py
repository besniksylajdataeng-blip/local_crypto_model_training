"""
XGBoost GPU experiments with Optuna. Run:
  cd btc-model && python src/train_xgb.py [--trials N] [--quick]
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import mean_absolute_error
from xgboost import XGBClassifier, XGBRegressor

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config import FEE_ROUND_TRIP_PCT, INTERVAL_DEFAULT, bar_hours_for, default_threshold_for, normalize_interval
from data_loader import exponential_sample_weights, load_train_val_test
from evaluate import compare_models, evaluate_model

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
PROGRESS_LOG = RESULTS_DIR / "training_progress.log"

optuna.logging.set_verbosity(optuna.logging.WARNING)


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _log_progress(line: str) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    msg = f"{_ts()} {line}"
    print(msg, flush=True)
    with open(PROGRESS_LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def _flush_results_json(results: List[Dict[str, Any]], path: Path) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)


def _flush_comparison_csv(results: List[Dict[str, Any]], path: Path) -> None:
    ok = [r for r in results if "error" not in r and "dir_acc_all" in r]
    if ok:
        compare_models(ok, path, verbose=False)


def _results_paths_for_interval(iv: str) -> Tuple[Path, Path]:
    """4h -> *_4h.* so default 1h JSON/CSV stay untouched; 1h overwrites legacy names."""
    if iv == "4h":
        return (
            RESULTS_DIR / "xgb_experiments_4h.json",
            RESULTS_DIR / "xgb_comparison_4h.csv",
        )
    return RESULTS_DIR / "xgb_experiments.json", RESULTS_DIR / "xgb_comparison.csv"


def _best_by_profit_factor(rows: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    ok = [r for r in rows if "error" not in r and "dir_acc_all" in r]
    if not ok:
        return None

    def pf_key(r: Dict[str, Any]) -> Tuple[float, float]:
        p = r.get("profit_factor", float("nan"))
        p = float(p) if np.isfinite(p) else -1.0
        d = r.get("dir_acc_trades", float("nan"))
        d = float(d) if np.isfinite(d) else 0.0
        return (p, d)

    return max(ok, key=pf_key)


def _load_experiments_json(path: Path) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _merge_experiment_json(existing: List[Dict[str, Any]], incoming: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Merge by evaluate `name`: replace matching rows in order of `existing`, append unseen names at end.
    Preserves row order for all experiments not in `incoming`.
    """
    inc = {r["name"]: r for r in incoming if r.get("name")}
    if not inc:
        return list(existing)
    out: List[Dict[str, Any]] = []
    used: set[str] = set()
    for r in existing:
        nm = r.get("name")
        if nm in inc:
            out.append(inc[nm])
            used.add(nm)
        else:
            out.append(r)
    for nm, r in inc.items():
        if nm not in used:
            out.append(r)
    return out


def _flush_merged_results(
    session_results: List[Dict[str, Any]],
    exp_json_path: Path,
    comparison_csv_path: Path,
    merge: bool,
) -> List[Dict[str, Any]]:
    """Write experiments JSON and comparison CSV; if merge, fold session_results into existing file."""
    if merge:
        prior = _load_experiments_json(exp_json_path)
        merged = _merge_experiment_json(prior, session_results)
        _flush_results_json(merged, exp_json_path)
        okm = [r for r in merged if "error" not in r and "dir_acc_all" in r]
        if okm:
            compare_models(okm, comparison_csv_path, verbose=False)
        return merged
    _flush_results_json(session_results, exp_json_path)
    _flush_comparison_csv(session_results, comparison_csv_path)
    return session_results


def _print_1h_vs_4h_if_available(best_4h: Optional[Dict[str, Any]]) -> None:
    """If legacy xgb_experiments.json contains any horizon=1h runs, compare to best 4h."""
    if not best_4h:
        return
    legacy = RESULTS_DIR / "xgb_experiments.json"
    rows = _load_experiments_json(legacy)
    rows_1h = [r for r in rows if r.get("horizon") == "1h" and "error" not in r and "dir_acc_all" in r]
    if not rows_1h:
        print("\n(No horizon=1h entries in results/xgb_experiments.json - skipping 1h vs 4h table.)\n")
        return
    b1 = _best_by_profit_factor(rows_1h)
    if not b1:
        return
    cols = [
        ("model", "name"),
        ("PF", "profit_factor"),
        ("dir_acc_trades", "dir_acc_trades"),
        ("total_pnl", "total_pnl"),
        ("win_rate", "win_rate"),
        ("n_trades", "n_trades"),
        ("compression", "compression_ratio"),
    ]
    print("\n" + "=" * 90)
    print("Best 1h (from xgb_experiments.json) vs best 4h (this run, xgb_experiments_4h.json)")
    print("=" * 90)
    hdr = f"{'metric':<22} {'1h':>20} {'4h':>20}"
    print(hdr)
    print("-" * 90)
    for label, key in cols:
        v1, v4 = b1.get(key), best_4h.get(key)
        if isinstance(v1, float):
            s1 = f"{v1:.6g}" if np.isfinite(v1) else str(v1)
        else:
            s1 = str(v1)
        if isinstance(v4, float):
            s4 = f"{v4:.6g}" if np.isfinite(v4) else str(v4)
        else:
            s4 = str(v4)
        print(f"{label:<22} {s1:>20} {s4:>20}")
    print("=" * 90 + "\n")


def _xgb_device_params() -> Dict[str, Any]:
    try:
        import xgboost as xgb

        _ = xgb.DeviceQuantileDMatrix  # noqa: F841
        return {"tree_method": "hist", "device": "cuda"}
    except Exception:
        return {"tree_method": "hist", "nthread": -1}


def _composite_val_objective(pred: np.ndarray, y_val: np.ndarray, threshold: float = 0.05) -> float:
    mae = mean_absolute_error(y_val, pred)
    mask = np.abs(pred) >= threshold
    if mask.sum() >= 40:
        dir_t = (np.sign(pred[mask]) == np.sign(y_val[mask])).mean()
        return mae - 0.45 * dir_t
    return mae


def _suggest_params(trial: optuna.Trial, low_reg: bool = False) -> Dict[str, Any]:
    dev = _xgb_device_params()
    p = {
        **dev,
        "max_depth": trial.suggest_int("max_depth", 3, 12),
        "subsample": trial.suggest_float("subsample", 0.5, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.5, 1.0),
        "learning_rate": trial.suggest_float("learning_rate", 0.005, 0.2, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 200, 2000),
    }
    if low_reg:
        p["min_child_weight"] = trial.suggest_float("lr_min_child_weight", 0.5, 8.0, log=True)
        p["reg_alpha"] = trial.suggest_float("lr_reg_alpha", 1e-10, 0.5, log=True)
        p["reg_lambda"] = trial.suggest_float("lr_reg_lambda", 1e-10, 2.0, log=True)
    else:
        p["min_child_weight"] = trial.suggest_float("min_child_weight", 1.0, 20.0, log=True)
        p["reg_alpha"] = trial.suggest_float("reg_alpha", 1e-8, 5.0, log=True)
        p["reg_lambda"] = trial.suggest_float("reg_lambda", 1e-8, 20.0, log=True)
    return p


def _train_quantile(
    X_tr: pd.DataFrame,
    y_tr: np.ndarray,
    X_val: pd.DataFrame,
    y_val: np.ndarray,
    alpha: float,
    n_trials: int,
    low_reg: bool = False,
    sample_weight: Optional[np.ndarray] = None,
    val_threshold: float = 0.05,
    optuna_seed: Optional[int] = None,
) -> Tuple[XGBRegressor, optuna.Study]:
    def objective(trial: optuna.Trial) -> float:
        params = _suggest_params(trial, low_reg=low_reg)
        est = XGBRegressor(
            objective="reg:quantileerror",
            quantile_alpha=alpha,
            random_state=42,
            **params,
        )
        est.fit(
            X_tr,
            y_tr,
            sample_weight=sample_weight,
            eval_set=[(X_val, y_val)],
            verbose=False,
        )
        pred = est.predict(X_val)
        return _composite_val_objective(pred, y_val, threshold=val_threshold)

    sampler = optuna.samplers.TPESampler(seed=optuna_seed) if optuna_seed is not None else None
    study = optuna.create_study(direction="minimize", sampler=sampler)
    study.optimize(objective, n_trials=n_trials, show_progress_bar=True)
    best = study.best_params.copy()
    best.update(_xgb_device_params())
    model = XGBRegressor(
        objective="reg:quantileerror",
        quantile_alpha=alpha,
        random_state=42,
        **best,
    )
    model.fit(
        X_tr,
        y_tr,
        sample_weight=sample_weight,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )
    return model, study


def run_q50_baseline(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    model, _ = _train_quantile(
        X_train, y_train, X_val, y_val, 0.5, n_trials, low_reg=False, val_threshold=thr
    )
    pred = model.predict(X_test)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODELS_DIR / "xgb_q50_baseline.json"))
    return evaluate_model("xgb_q50_baseline", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def run_q50_low_reg(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    model, _ = _train_quantile(
        X_train, y_train, X_val, y_val, 0.5, n_trials, low_reg=True, val_threshold=thr
    )
    pred = model.predict(X_test)
    model.save_model(str(MODELS_DIR / "xgb_q50_lowreg.json"))
    return evaluate_model("xgb_q50_lowreg", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def run_hybrid(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    y_bin_tr = (y_train > 0).astype(np.int32)
    y_bin_val = (y_val > 0).astype(np.int32)

    def obj_cls(trial: optuna.Trial) -> float:
        params = _suggest_params(trial, low_reg=False)
        clf = XGBClassifier(
            objective="binary:logistic",
            eval_metric="logloss",
            random_state=42,
            **params,
        )
        clf.fit(X_train, y_bin_tr, eval_set=[(X_val, y_bin_val)], verbose=False)
        p_up = clf.predict_proba(X_val)[:, 1]
        return mean_absolute_error(y_bin_val.astype(float), p_up)

    study_c = optuna.create_study(direction="minimize")
    study_c.optimize(obj_cls, n_trials=n_trials, show_progress_bar=True)
    bp = study_c.best_params.copy()
    bp.update(_xgb_device_params())
    clf = XGBClassifier(objective="binary:logistic", eval_metric="logloss", random_state=42, **bp)
    clf.fit(X_train, y_bin_tr, eval_set=[(X_val, y_bin_val)], verbose=False)

    def obj_reg(trial: optuna.Trial) -> float:
        params = _suggest_params(trial, low_reg=False)
        reg = XGBRegressor(objective="reg:squarederror", random_state=42, **params)
        reg.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
        return _composite_val_objective(reg.predict(X_val), y_val, threshold=thr)

    study_r = optuna.create_study(direction="minimize")
    study_r.optimize(obj_reg, n_trials=n_trials, show_progress_bar=True)
    br = study_r.best_params.copy()
    br.update(_xgb_device_params())
    reg = XGBRegressor(objective="reg:squarederror", random_state=42, **br)
    reg.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    p_up_te = clf.predict_proba(X_test)[:, 1]
    mag_te = reg.predict(X_test)
    mag_val = reg.predict(X_val)
    scale = float(np.std(y_val) / (np.std(mag_val) + 1e-12))
    scale = float(np.clip(scale, 0.5, 50.0))
    pred = (2.0 * p_up_te - 1.0) * np.abs(mag_te) * scale

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODELS_DIR / "xgb_hybrid.pkl", "wb") as f:
        pickle.dump({"classifier": clf, "regressor": reg, "scale": scale}, f)

    return evaluate_model("xgb_hybrid_clf_reg", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def run_q50_exp_weight(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    w = exponential_sample_weights(len(y_train), half_life_hours=4380.0, bar_hours=bar_hours)
    model, _ = _train_quantile(
        X_train,
        y_train,
        X_val,
        y_val,
        0.5,
        n_trials,
        low_reg=False,
        sample_weight=w,
        val_threshold=thr,
    )
    pred = model.predict(X_test)
    model.save_model(str(MODELS_DIR / "xgb_q50_expdecay.json"))
    return evaluate_model("xgb_q50_expdecay_4380h", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def run_multi_quantile_avg(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    nt = max(30, n_trials // 3)
    preds_te: List[np.ndarray] = []
    for alpha in (0.4, 0.5, 0.6):
        m, _ = _train_quantile(
            X_train, y_train, X_val, y_val, alpha, nt, low_reg=False, val_threshold=thr
        )
        preds_te.append(m.predict(X_test))
        m.save_model(str(MODELS_DIR / f"xgb_q{int(alpha * 100)}.json"))
    pred = np.mean(np.stack(preds_te, axis=0), axis=0)
    return evaluate_model("xgb_multiq_avg_40_50_60", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def run_pseudohuber(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours

    def objective(trial: optuna.Trial) -> float:
        params = _suggest_params(trial, low_reg=False)
        huber_slope = trial.suggest_float("huber_slope", 0.5, 5.0)
        est = XGBRegressor(
            objective="reg:pseudohubererror",
            huber_slope=huber_slope,
            random_state=42,
            **params,
        )
        est.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
        return _composite_val_objective(est.predict(X_val), y_val, threshold=thr)

    study = optuna.create_study(direction="minimize")
    study.optimize(objective, n_trials=n_trials, show_progress_bar=True)
    best = study.best_params.copy()
    huber_slope = float(best.pop("huber_slope"))
    best.update(_xgb_device_params())
    model = XGBRegressor(
        objective="reg:pseudohubererror",
        huber_slope=huber_slope,
        random_state=42,
        **best,
    )
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    pred = model.predict(X_test)
    model.save_model(str(MODELS_DIR / "xgb_pseudohuber.json"))
    return evaluate_model("xgb_pseudohuber", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def run_two_stage_regime(
    X_train,
    y_train,
    X_val,
    y_val,
    X_test,
    y_test,
    n_trials: int,
    thr: float,
    fee: float,
    hz: str,
    bar_hours: int = 1,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    col = "vol_24h"
    vol_split = float(X_train[col].median())
    hi_mask_tr = X_train[col].values > vol_split
    lo_mask_tr = ~hi_mask_tr

    if hz == "4h":
        reg_paths = {
            "high": MODELS_DIR / "two_stage_4h_regime_high.json",
            "low": MODELS_DIR / "two_stage_4h_regime_low.json",
        }
        meta_path = RESULTS_DIR / "xgb_two_stage_meta_4h.json"
    else:
        reg_paths = {
            "high": MODELS_DIR / "xgb_regime_high.json",
            "low": MODELS_DIR / "xgb_regime_low.json",
        }
        meta_path = RESULTS_DIR / "xgb_two_stage_meta.json"

    def fit_split(Xt: pd.DataFrame, yt: np.ndarray, Xv: pd.DataFrame, yv: np.ndarray, tag: str) -> XGBRegressor:
        if len(Xt) < 200:
            return _train_quantile(
                X_train, y_train, X_val, y_val, 0.5, n_trials, low_reg=False, val_threshold=thr
            )[0]
        m, _ = _train_quantile(
            Xt, yt, Xv, yv, 0.5, max(40, n_trials // 2), low_reg=False, val_threshold=thr
        )
        m.save_model(str(reg_paths[tag]))
        return m

    hi_tr, y_hi = X_train.loc[hi_mask_tr], y_train[hi_mask_tr]
    lo_tr, y_lo = X_train.loc[lo_mask_tr], y_train[lo_mask_tr]
    hi_va = X_val[X_val[col] > vol_split]
    lo_va = X_val[X_val[col] <= vol_split]
    y_hi_v = y_val[X_val[col].values > vol_split]
    y_lo_v = y_val[X_val[col].values <= vol_split]

    m_hi = fit_split(hi_tr, y_hi, hi_va, y_hi_v, "high")
    m_lo = fit_split(lo_tr, y_lo, lo_va, y_lo_v, "low")

    pred = np.empty(len(X_test), dtype=np.float64)
    hi_te = X_test[col].values > vol_split
    pred[hi_te] = m_hi.predict(X_test.loc[hi_te])
    pred[~hi_te] = m_lo.predict(X_test.loc[~hi_te])

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"threshold_vol_24h": vol_split, "horizon": hz}, f, indent=2)

    return evaluate_model("xgb_two_stage_vol_regime", pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=200)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--csv", type=str, default=None)
    parser.add_argument("--interval", type=str, default=INTERVAL_DEFAULT, help="1h or 4h (default from config)")
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="|pred| trade cutoff in %% (default: interval-specific from config)",
    )
    parser.add_argument(
        "--experiments",
        type=str,
        default=None,
        help="Comma-separated subset, e.g. q50_baseline,hybrid (default: all 7)",
    )
    parser.add_argument(
        "--merge-results",
        action="store_true",
        help="Merge this run into existing experiments JSON/CSV by model name (partial re-run).",
    )
    args = parser.parse_args()
    n_trials = 12 if args.quick else args.trials

    iv = normalize_interval(args.interval)
    bh = bar_hours_for(iv)
    thr = float(args.threshold) if args.threshold is not None else default_threshold_for(iv)
    fee = FEE_ROUND_TRIP_PCT

    csv_path = Path(args.csv) if args.csv else None
    X_train, y_train, X_val, y_val, X_test, y_test, feature_cols = load_train_val_test(csv_path, interval=iv)
    print(
        f"interval={iv} train={X_train.shape} val={X_val.shape} test={X_test.shape} | "
        f"{len(feature_cols)} features | trials={n_trials} | eval_threshold={thr}%"
    )

    results: List[Dict[str, Any]] = []

    runners: List[Tuple[str, Callable[[], Tuple[Dict[str, Any], np.ndarray]]]] = [
        (
            "q50_baseline",
            lambda: run_q50_baseline(
                X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh
            ),
        ),
        (
            "q50_low_reg",
            lambda: run_q50_low_reg(
                X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh
            ),
        ),
        (
            "hybrid",
            lambda: run_hybrid(X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh),
        ),
        (
            "q50_exp",
            lambda: run_q50_exp_weight(
                X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh
            ),
        ),
        (
            "multi_q",
            lambda: run_multi_quantile_avg(
                X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh
            ),
        ),
        (
            "pseudohuber",
            lambda: run_pseudohuber(
                X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh
            ),
        ),
        (
            "two_stage",
            lambda: run_two_stage_regime(
                X_train, y_train, X_val, y_val, X_test, y_test, n_trials, thr, fee, iv, bh
            ),
        ),
    ]

    if args.experiments:
        want = {x.strip() for x in args.experiments.split(",") if x.strip()}
        known = {name for name, _ in runners}
        bad = want - known
        if bad:
            raise SystemExit(f"Unknown --experiments: {bad}. Valid: {sorted(known)}")
        runners = [(n, f) for n, f in runners if n in want]
        if not runners:
            raise SystemExit("--experiments matched nothing")

    n_total = len(runners)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    exp_json_path, comparison_csv_path = _results_paths_for_interval(iv)
    exp_note = f"experiments={args.experiments}" if args.experiments else "experiments=all"
    merge_note = " merge_results=1" if args.merge_results else ""
    _log_progress(
        f"=== train_xgb start interval={iv} trials={n_trials} quick={args.quick} "
        f"eval_threshold={thr}% out_json={exp_json_path.name} out_csv={comparison_csv_path.name} "
        f"{exp_note}{merge_note} ==="
    )

    for idx, (name, fn) in enumerate(runners, start=1):
        label = {
            "q50_baseline": "Q50 baseline",
            "q50_low_reg": "Q50 low regularization",
            "hybrid": "Hybrid",
            "q50_exp": "Q50 + exponential sample weights",
            "multi_q": "Multi-quantile Q40–60 average",
            "pseudohuber": "Pseudo-Huber regression",
            "two_stage": "Two-stage vol regime",
        }.get(name, name)
        _log_progress(f"Starting experiment {idx}/{n_total}: {label} ({name})...")
        t0 = time.perf_counter()
        try:
            ev, _pred = fn()
            results.append(ev)
            dt = time.perf_counter() - t0
            _log_progress(f"Experiment {idx}/{n_total} complete in {dt:.1f}s - {ev.get('name', name)}")
        except Exception as e:
            import traceback

            traceback.print_exc()
            dt = time.perf_counter() - t0
            results.append({"name": f"{name}_ERROR", "dir_acc_all": float("nan"), "error": str(e)})
            _log_progress(f"Experiment {idx}/{n_total} FAILED after {dt:.1f}s: {e}")

        _flush_merged_results(results, exp_json_path, comparison_csv_path, args.merge_results)

    final_rows = _load_experiments_json(exp_json_path) if args.merge_results else results
    ok = [r for r in final_rows if "error" not in r and "dir_acc_all" in r]
    if ok:
        compare_models(ok, comparison_csv_path, verbose=True)
        best = max(
            ok,
            key=lambda r: (
                r.get("profit_factor", 0) if np.isfinite(r.get("profit_factor", np.nan)) else -1,
                r.get("dir_acc_trades", 0),
            ),
        )
        _log_progress(
            f"=== train_xgb finished. Best (PF heuristic): {best.get('name')} PF={best.get('profit_factor')} ==="
        )
        if args.merge_results and iv == "4h":
            n_expect = len(ok)
            _log_progress(f"merge-results: {n_expect} experiment rows in {exp_json_path.name}")
        if iv == "4h":
            _print_1h_vs_4h_if_available(best)


if __name__ == "__main__":
    main()
