"""
Ensemble: simple average, validation-tuned weighted average (sum-to-1), Ridge stacking.
Loads `models/xgb*.json`, `lstm.pt` + `lstm_meta.pkl`, `transformer.pt` + `transformer_meta.pkl`.
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn as nn
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from config import FEE_ROUND_TRIP_PCT, INTERVAL_DEFAULT, default_threshold_for, normalize_interval
from data_loader import load_train_val_test
from evaluate import compare_models, evaluate_model
from train_lstm import LSTMRegressor, _build_sequences as lstm_seq
from train_transformer import TemporalTransformer, _build_sequences as trans_seq

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"


def _load_xgb_models():
    from xgboost import XGBRegressor

    out: List[Tuple[str, XGBRegressor]] = []
    for p in sorted(MODELS_DIR.glob("xgb*.json")):
        m = XGBRegressor()
        m.load_model(str(p))
        out.append((p.stem, m))
    return out


def _load_lstm(device: torch.device):
    p, meta_p = MODELS_DIR / "lstm.pt", MODELS_DIR / "lstm_meta.pkl"
    if not p.is_file() or not meta_p.is_file():
        return None
    with open(meta_p, "rb") as f:
        meta = pickle.load(f)
    n_feat = len(meta["feature_cols"])
    model = LSTMRegressor(n_feat, int(meta["hidden"]), int(meta["num_layers"]), float(meta["dropout"]))
    model.load_state_dict(torch.load(p, map_location=device))
    model.to(device)
    model.eval()
    return model, meta


def _load_transformer(device: torch.device):
    p, meta_p = MODELS_DIR / "transformer.pt", MODELS_DIR / "transformer_meta.pkl"
    if not p.is_file() or not meta_p.is_file():
        return None
    with open(meta_p, "rb") as f:
        meta = pickle.load(f)
    n_feat = len(meta["feature_cols"])
    model = TemporalTransformer(n_feat, int(meta["d_model"]), 4, int(meta["num_layers"]), float(meta["dropout"]))
    model.load_state_dict(torch.load(p, map_location=device))
    model.to(device)
    model.eval()
    return model, meta


@torch.no_grad()
def _run_seq_batches(model: nn.Module, Xseq: np.ndarray, device: torch.device) -> np.ndarray:
    batch = 1024
    x_t = torch.from_numpy(Xseq.astype(np.float32))
    outs: List[np.ndarray] = []
    for i in range(0, len(x_t), batch):
        outs.append(model(x_t[i : i + batch].to(device)).cpu().numpy())
    return np.concatenate(outs, axis=0)


def _val_seq_preds(
    X_train_df,
    X_val_df,
    model: nn.Module,
    meta: dict,
    builder,
    device: torch.device,
) -> np.ndarray:
    """Predictions on validation rows (same length as X_val)."""
    scaler: StandardScaler = meta["scaler"]
    w = int(meta["window"])
    n_train = len(X_train_df)
    n_val = len(X_val_df)
    X_tv = np.vstack([X_train_df.values, X_val_df.values])
    X_tv_s = scaler.transform(X_tv)
    y_dummy = np.zeros(len(X_tv))
    Xseq, _ = builder(X_tv_s, y_dummy, w)
    # end-index i in X_tv maps to sequence row r = i - (w - 1); val spans i in [n_train, n_train+n_val-1]
    r0 = n_train - w + 1
    part = Xseq[r0 : r0 + n_val]
    return _run_seq_batches(model, part, device)


def _test_seq_preds(X_test_df, model: nn.Module, meta: dict, builder, device: torch.device) -> np.ndarray:
    scaler: StandardScaler = meta["scaler"]
    w = int(meta["window"])
    Xs = scaler.transform(X_test_df.values)
    y_dummy = np.zeros(len(Xs))
    Xseq, _ = builder(Xs, y_dummy, w)
    return _run_seq_batches(model, Xseq, device)


def _align(
    preds: Dict[str, np.ndarray],
    y: np.ndarray,
    offsets: Dict[str, int],
) -> Tuple[np.ndarray, np.ndarray, List[str], int]:
    start = max(offsets.values()) if offsets else 0
    names = sorted(preds.keys())
    cropped = []
    for n in names:
        off = offsets[n]
        d = start - off
        cropped.append(preds[n][d:])
    mlen = min(len(x) for x in cropped)
    mat = np.column_stack([x[:mlen] for x in cropped])
    y_s = y[start : start + mlen]
    return y_s, mat, names, start


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=str, default=None)
    parser.add_argument("--interval", type=str, default=INTERVAL_DEFAULT)
    parser.add_argument("--threshold", type=float, default=None)
    args = parser.parse_args()
    csv_path = Path(args.csv) if args.csv else None

    iv = normalize_interval(args.interval)
    thr = float(args.threshold) if args.threshold is not None else default_threshold_for(iv)
    fee = FEE_ROUND_TRIP_PCT

    X_train_df, y_train, X_val_df, y_val, X_test_df, y_test, _ = load_train_val_test(
        csv_path, interval=iv
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    preds_val: Dict[str, np.ndarray] = {}
    preds_test: Dict[str, np.ndarray] = {}
    off_val: Dict[str, int] = {}
    off_test: Dict[str, int] = {}

    for name, m in _load_xgb_models():
        preds_val[name] = m.predict(X_val_df.values).astype(np.float64)
        preds_test[name] = m.predict(X_test_df.values).astype(np.float64)
        off_val[name] = 0
        off_test[name] = 0

    lstm = _load_lstm(device)
    if lstm:
        model, meta = lstm
        w = int(meta["window"]) - 1
        preds_val["lstm"] = _val_seq_preds(X_train_df, X_val_df, model, meta, lstm_seq, device)
        preds_test["lstm"] = _test_seq_preds(X_test_df, model, meta, lstm_seq, device)
        off_val["lstm"] = w
        off_test["lstm"] = w

    tr = _load_transformer(device)
    if tr:
        model, meta = tr
        w = int(meta["window"]) - 1
        preds_val["transformer"] = _val_seq_preds(X_train_df, X_val_df, model, meta, trans_seq, device)
        preds_test["transformer"] = _test_seq_preds(X_test_df, model, meta, trans_seq, device)
        off_val["transformer"] = w
        off_test["transformer"] = w

    if not preds_test:
        print("No models found under models/. Run training scripts first.")
        return

    y_val_a, P_val, names_v, _ = _align(preds_val, y_val, off_val)
    y_test_a, P_test, names_t, start = _align(preds_test, y_test, off_test)
    assert names_v == names_t
    names = names_v

    results = []
    results.append(
        evaluate_model("ensemble_simple_avg", P_test.mean(axis=1), y_test_a, threshold=thr, fee=fee, horizon=iv)
    )

    def mse_w(wv: np.ndarray) -> float:
        return float(np.mean((P_val @ wv - y_val_a) ** 2))

    try:
        from scipy.optimize import minimize

        x0 = np.ones(len(names)) / len(names)
        cons = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}
        bnds = tuple((0.0, 1.0) for _ in names)
        sol = minimize(mse_w, x0, bounds=bnds, constraints=cons, method="SLSQP")
        w_opt = sol.x
    except Exception:
        w_opt = np.ones(len(names)) / len(names)

    results.append(
        evaluate_model(
            "ensemble_weighted_val_mse", P_test @ w_opt, y_test_a, threshold=thr, fee=fee, horizon=iv
        )
    )

    ridge = Ridge(alpha=1.0, fit_intercept=True)
    ridge.fit(P_val, y_val_a)
    results.append(
        evaluate_model(
            "ensemble_ridge_stack", ridge.predict(P_test), y_test_a, threshold=thr, fee=fee, horizon=iv
        )
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "ensemble_weights.json", "w") as f:
        json.dump(
            {"models": names, "weights": w_opt.tolist(), "ridge_coef": ridge.coef_.tolist()},
            f,
            indent=2,
        )
    compare_models(results, RESULTS_DIR / "ensemble_comparison.csv")
    with open(RESULTS_DIR / "ensemble_meta.json", "w") as f:
        json.dump({"names": names, "test_start_offset": start, "n_aligned": len(y_test_a)}, f, indent=2)
    print("Saved ensemble results. Models:", names)


if __name__ == "__main__":
    main()
