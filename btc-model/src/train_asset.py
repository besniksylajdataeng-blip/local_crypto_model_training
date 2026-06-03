"""
Generic Kraken OHLCVT (headerless) -> 4h XGBoost training for any USD-quoted asset.

  cd btc-model && python src/train_asset.py --asset SHIB --csv History/SHIB/SHIBUSD_60.csv --trials 10 --experiments q50_baseline q50_lowreg
"""
from __future__ import annotations

import argparse
import json
import pickle
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import mean_absolute_error
from xgboost import XGBClassifier, XGBRegressor

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config import FEE_ROUND_TRIP_PCT, bar_hours_for, normalize_interval
from data_loader import exponential_sample_weights, resample_ohlcv_to_4h
from evaluate import compare_models, evaluate_model
from features import engineer_features
from train_xgb import (
    _composite_val_objective,
    _suggest_params,
    _train_quantile,
    _xgb_device_params,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"

optuna.logging.set_verbosity(optuna.logging.WARNING)

INTERVAL_ASSET = "4h"

# Set in main() before any experiment runners execute.
_RUN = SimpleNamespace(
    model_slug="asset",
    results_tag="ASSET",
    asset_label="asset",
    exp_json=RESULTS_DIR / "xgb_experiments_ASSET_4h.json",
    comparison_csv=RESULTS_DIR / "xgb_comparison_ASSET_4h.csv",
    progress_log=RESULTS_DIR / "training_progress_ASSET.log",
)


def normalize_asset_results_tag(asset: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", asset.strip())
    s = s.strip("_")
    if not s:
        raise ValueError("--asset must contain at least one alphanumeric character")
    return s.upper()


def _mf(part: str) -> str:
    """Model / metric name fragment: {slug}_{part} (e.g. shib_q50_baseline)."""
    return f"{_RUN.model_slug}_{part}"


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _log_progress(line: str) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    msg = f"{_ts()} {line}"
    print(msg, flush=True)
    with open(_RUN.progress_log, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def _flush_results_json(results: List[Dict[str, Any]], path: Path) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)


def _flush_comparison_csv(results: List[Dict[str, Any]], path: Path) -> None:
    ok = [r for r in results if "error" not in r and "dir_acc_all" in r]
    if ok:
        compare_models(ok, path, verbose=False)


def load_asset_raw_csv(
    csv_path: Path,
    *,
    interval: str = INTERVAL_ASSET,
    asset_label: str = "asset",
) -> pd.DataFrame:
    """Load headerless Kraken OHLCVT 1h CSV; resample to 4h when interval is 4h."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"CSV not found: {path}")
    names = ["date", "open", "high", "low", "close", "volume", "trades"]
    df = pd.read_csv(path, header=None, names=names, low_memory=False)
    df["date"] = pd.to_datetime(df["date"], unit="s", utc=True, errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").set_index("date")
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close", "volume"])
    n_1h = len(df)
    t0, t1 = df.index.min(), df.index.max()
    print(
        f"{asset_label} 1h bars loaded: {n_1h} | UTC range [{t0}] - [{t1}]",
        flush=True,
    )

    df["volume_btc"] = df["volume"]
    df["volume_usdt"] = df["close"] * df["volume"]
    df = df.drop(columns=["volume", "trades"], errors="ignore")

    iv = normalize_interval(interval)
    if iv == "4h":
        df = resample_ohlcv_to_4h(df)
        n4 = len(df)
        u0, u1 = df.index.min(), df.index.max()
        print(
            f"{asset_label} 4h bars after resample: {n4} | UTC range [{u0}] - [{u1}]",
            flush=True,
        )
    elif iv != "1h":
        raise ValueError(interval)
    return df


def compute_signal_threshold_median_abs_pct(y_trainval: np.ndarray) -> float:
    y = np.asarray(y_trainval, dtype=np.float64).ravel()
    y = y[np.isfinite(y)]
    if len(y) == 0:
        raise ValueError("No finite returns for threshold")
    return float(np.median(np.abs(y)))


def build_train_val_test_splits(
    df: pd.DataFrame,
    interval: str = INTERVAL_ASSET,
    test_frac: float = 0.2,
    val_frac_of_train: float = 0.125,
) -> Tuple[
    pd.DataFrame,
    np.ndarray,
    pd.DataFrame,
    np.ndarray,
    pd.DataFrame,
    np.ndarray,
    List[str],
    float,
]:
    iv = normalize_interval(interval)
    bh = bar_hours_for(iv)
    c = df["close"]
    target = (c.shift(-1) / c - 1.0) * 100.0

    X_all, feature_cols = engineer_features(df, bar_hours=bh)
    valid = target.notna() & np.isfinite(target)
    for col in feature_cols:
        valid &= X_all[col].notna() & np.isfinite(X_all[col])
    X_all = X_all.loc[valid]
    y_all = target.loc[valid].values.astype(np.float64)

    n = len(X_all)
    if n < 100:
        raise ValueError(f"Too few rows after cleaning: {n}")

    n_test = max(1, int(n * test_frac))
    train_pool_end = n - n_test
    if train_pool_end < 50:
        raise ValueError("Train+val pool too small; reduce test_frac.")

    n_val = max(50, int(train_pool_end * val_frac_of_train))
    n_train = train_pool_end - n_val
    if n_train < 50:
        raise ValueError("Train split too small.")

    y_trainval = y_all[:train_pool_end]
    thr_pct = compute_signal_threshold_median_abs_pct(y_trainval)

    X_train = X_all.iloc[:n_train]
    y_train = y_all[:n_train]
    X_val = X_all.iloc[n_train:train_pool_end]
    y_val = y_all[n_train:train_pool_end]
    X_test = X_all.iloc[train_pool_end:]
    y_test = y_all[train_pool_end:]

    return X_train, y_train, X_val, y_val, X_test, y_test, feature_cols, thr_pct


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
    bar_hours: int = 4,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    model, _ = _train_quantile(
        X_train, y_train, X_val, y_val, 0.5, n_trials, low_reg=False, val_threshold=thr
    )
    pred = model.predict(X_test)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODELS_DIR / f"{_mf('q50_baseline')}.json"))
    return evaluate_model(_mf("q50_baseline"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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
    bar_hours: int = 4,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    model, _ = _train_quantile(
        X_train, y_train, X_val, y_val, 0.5, n_trials, low_reg=True, val_threshold=thr
    )
    pred = model.predict(X_test)
    model.save_model(str(MODELS_DIR / f"{_mf('q50_lowreg')}.json"))
    return evaluate_model(_mf("q50_lowreg"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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
    bar_hours: int = 4,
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
    with open(MODELS_DIR / f"{_mf('hybrid')}.pkl", "wb") as f:
        pickle.dump({"classifier": clf, "regressor": reg, "scale": scale}, f)

    return evaluate_model(_mf("hybrid_clf_reg"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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
    bar_hours: int = 4,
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
    model.save_model(str(MODELS_DIR / f"{_mf('q50_expdecay')}.json"))
    return evaluate_model(_mf("q50_expdecay_4380h"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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
    bar_hours: int = 4,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    nt = max(30, n_trials // 3)
    preds_te: List[np.ndarray] = []
    for alpha in (0.4, 0.5, 0.6):
        m, _ = _train_quantile(
            X_train, y_train, X_val, y_val, alpha, nt, low_reg=False, val_threshold=thr
        )
        preds_te.append(m.predict(X_test))
        m.save_model(str(MODELS_DIR / f"{_mf(f'q{int(alpha * 100)}')}.json"))
    pred = np.mean(np.stack(preds_te, axis=0), axis=0)
    return evaluate_model(_mf("multiq_avg_40_50_60"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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
    bar_hours: int = 4,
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
    model.save_model(str(MODELS_DIR / f"{_mf('pseudohuber')}.json"))
    return evaluate_model(_mf("pseudohuber"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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
    bar_hours: int = 4,
) -> Tuple[Dict[str, Any], np.ndarray]:
    _ = bar_hours
    col = "vol_24h"
    vol_split = float(X_train[col].median())
    hi_mask_tr = X_train[col].values > vol_split
    lo_mask_tr = ~hi_mask_tr

    reg_paths = {
        "high": MODELS_DIR / f"{_mf('two_stage_4h_regime_high')}.json",
        "low": MODELS_DIR / f"{_mf('two_stage_4h_regime_low')}.json",
    }
    meta_path = RESULTS_DIR / f"{_mf('two_stage_meta_4h')}.json"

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
        json.dump(
            {"threshold_vol_24h": vol_split, "horizon": hz, "asset": _RUN.results_tag},
            f,
            indent=2,
        )

    return evaluate_model(_mf("two_stage_vol_regime"), pred, y_test, threshold=thr, fee=fee, horizon=hz), pred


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


def main() -> None:
    global _RUN
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset", type=str, required=True, help="Asset symbol (e.g. SHIB, used in output paths)")
    parser.add_argument("--csv", type=str, required=True, help="Path to Kraken OHLCVT 1h CSV (repo-relative or absolute)")
    parser.add_argument("--trials", type=int, default=200)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Override |pred| trade cutoff in %% (default: median |next-bar return| on train+val)",
    )
    parser.add_argument(
        "--experiments",
        nargs="+",
        default=None,
        metavar="NAME",
        help="Subset of experiment keys (default: all 7)",
    )
    parser.add_argument("--merge-results", action="store_true")
    args = parser.parse_args()
    n_trials = 12 if args.quick else args.trials

    results_tag = normalize_asset_results_tag(args.asset)
    model_slug = results_tag.lower()
    csv_path = Path(args.csv)
    if not csv_path.is_absolute():
        csv_path = REPO_ROOT / csv_path

    _RUN = SimpleNamespace(
        model_slug=model_slug,
        results_tag=results_tag,
        asset_label=results_tag,
        exp_json=RESULTS_DIR / f"xgb_experiments_{results_tag}_4h.json",
        comparison_csv=RESULTS_DIR / f"xgb_comparison_{results_tag}_4h.csv",
        progress_log=RESULTS_DIR / f"training_progress_{results_tag}.log",
    )

    iv = normalize_interval(INTERVAL_ASSET)
    bh = bar_hours_for(iv)
    fee = FEE_ROUND_TRIP_PCT

    df = load_asset_raw_csv(csv_path, interval=iv, asset_label=_RUN.asset_label)
    n4 = len(df)
    if n4 < 500:
        print(
            f"SKIP: only {n4} 4h bars (< 500). Need at least 500 4h bars for training.",
            flush=True,
        )
        raise SystemExit(0)
    if n4 < 1000:
        print(
            f"WARNING: {n4} 4h bars (< 1000). Results may be noisy.",
            flush=True,
        )

    try:
        X_train, y_train, X_val, y_val, X_test, y_test, feature_cols, thr_data = build_train_val_test_splits(
            df, interval=iv
        )
    except ValueError as e:
        print(f"SKIP: {e}", flush=True)
        raise SystemExit(0) from e

    thr = float(args.threshold) if args.threshold is not None else thr_data

    print(
        f"{_RUN.asset_label} signal threshold (median |4h next-bar return| on train+val, %%): {thr_data:.8g}"
        + (f"  [overridden to {thr:.8g}]" if args.threshold is not None else "")
    )
    print(
        f"interval={iv} train={X_train.shape} val={X_val.shape} test={X_test.shape} | "
        f"{len(feature_cols)} features | trials={n_trials} | eval_threshold={thr}% | fee={fee}% (round-trip)"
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

    EXPERIMENT_ALIASES = {"q50_lowreg": "q50_low_reg"}

    if args.experiments:
        want: set[str] = set()
        for tok in args.experiments:
            for part in str(tok).replace(",", " ").split():
                p = part.strip()
                if p:
                    want.add(EXPERIMENT_ALIASES.get(p, p))
        known = {name for name, _ in runners}
        bad = want - known
        if bad:
            raise SystemExit(f"Unknown --experiments: {bad}. Valid: {sorted(known)}")
        runners = [(n, f) for n, f in runners if n in want]
        if not runners:
            raise SystemExit("--experiments matched nothing")

    n_total = len(runners)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    exp_note = f"experiments={args.experiments}" if args.experiments else "experiments=all"
    merge_note = " merge_results=1" if args.merge_results else ""
    _log_progress(
        f"=== train_asset ({_RUN.results_tag}) start interval={iv} trials={n_trials} quick={args.quick} "
        f"eval_threshold={thr}% threshold_data={thr_data}% out_json={_RUN.exp_json.name} out_csv={_RUN.comparison_csv.name} "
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

        _flush_merged_results(results, _RUN.exp_json, _RUN.comparison_csv, args.merge_results)

    final_rows = _load_experiments_json(_RUN.exp_json) if args.merge_results else results
    ok = [r for r in final_rows if "error" not in r and "dir_acc_all" in r]
    if ok:

        def _pf_sort_key(r: Dict[str, Any]) -> float:
            p = r.get("profit_factor", float("nan"))
            return float(p) if np.isfinite(p) else float("-inf")

        ok_by_pf = sorted(ok, key=_pf_sort_key, reverse=True)
        compare_models(ok_by_pf, _RUN.comparison_csv, verbose=True)
        best = max(
            ok,
            key=lambda r: (
                r.get("profit_factor", 0) if np.isfinite(r.get("profit_factor", np.nan)) else -1,
                r.get("dir_acc_trades", 0),
            ),
        )
        _log_progress(
            f"=== train_asset ({_RUN.results_tag}) finished. Best (PF heuristic): {best.get('name')} PF={best.get('profit_factor')} ==="
        )


if __name__ == "__main__":
    main()
