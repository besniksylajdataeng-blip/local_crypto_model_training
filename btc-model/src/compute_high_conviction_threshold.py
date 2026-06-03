"""
Compute high-conviction signal threshold for a saved q50_lowreg model:
- Reloads the same dataset/split as train_asset.py.
- Loads the saved XGB JSON model.
- Predicts on the test split.
- Reports key percentiles of |predictions|, defaulting --pct 90.

  python src/compute_high_conviction_threshold.py \
    --asset FIL --csv Kraken_OHLCVT/master_q4/FILUSD_60.csv
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

import numpy as np

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from train_asset import build_train_val_test_splits, load_asset_raw_csv  # noqa: E402
from xgboost import Booster, DMatrix  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
RESULTS_DIR = PROJECT_ROOT / "results"
MODELS_DIR = PROJECT_ROOT / "models"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--asset", required=True)
    p.add_argument("--csv", required=True)
    p.add_argument("--variant", default="q50_lowreg")
    p.add_argument("--interval", default="4h")
    p.add_argument("--pct", type=float, default=90.0)
    args = p.parse_args()

    slug = args.asset.strip().lower()
    tag = args.asset.strip().upper()
    csv_path = Path(args.csv)
    if not csv_path.is_absolute():
        csv_path = REPO_ROOT / csv_path

    df = load_asset_raw_csv(csv_path, interval=args.interval, asset_label=tag)
    X_tr, y_tr, X_va, y_va, X_te, y_te, fcols, thr_data = build_train_val_test_splits(
        df, interval=args.interval
    )

    model_path = MODELS_DIR / f"{slug}_{args.variant}.json"
    if not model_path.is_file():
        raise SystemExit(f"Model not found: {model_path}")
    booster = Booster()
    booster.load_model(str(model_path))
    pred = booster.predict(DMatrix(X_te[fcols].values, feature_names=fcols))
    pred = np.asarray(pred, dtype=np.float64).ravel()
    abs_pred = np.abs(pred[np.isfinite(pred)])

    pcts = [50.0, 70.0, 80.0, args.pct, 95.0]
    pcts = sorted(set(round(x, 2) for x in pcts))
    levels: Dict[str, float] = {f"p{p:g}": float(np.percentile(abs_pred, p)) for p in pcts}

    out = {
        "asset": tag,
        "variant": args.variant,
        "model_path": str(model_path),
        "csv_path": str(csv_path),
        "interval": args.interval,
        "n_features": len(fcols),
        "n_train": int(len(X_tr)),
        "n_val": int(len(X_va)),
        "n_test": int(len(X_te)),
        "data_threshold_median_abs_trainval_pct": float(thr_data),
        "abs_pred_test_stats": {
            "n": int(len(abs_pred)),
            "min": float(np.min(abs_pred)),
            "max": float(np.max(abs_pred)),
            "mean": float(np.mean(abs_pred)),
            "median": float(np.median(abs_pred)),
            "std": float(np.std(abs_pred)),
        },
        "abs_pred_percentiles": levels,
        "high_conviction_pct_chosen": args.pct,
        "threshold_pct": float(np.percentile(abs_pred, args.pct)),
        "high_conviction_threshold_abs_pred": float(np.percentile(abs_pred, args.pct)),
    }

    out_path = RESULTS_DIR / f"high_conviction_{tag}_4h_{args.variant}.json"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=str)
    print(json.dumps(out, indent=2, default=str), flush=True)
    print(f"Saved {out_path}", flush=True)


if __name__ == "__main__":
    main()
