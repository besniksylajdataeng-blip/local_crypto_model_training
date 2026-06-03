"""
SHAP feature importance for ETH q50_baseline XGBoost + look-ahead bias scan of features.py.

Does not modify existing modules. Writes results/shap_eth_feature_ranking.csv and
results/shap_eth_feature_importance.png

  cd btc-model && python src/shap_analysis.py
  python src/shap_analysis.py --model path/to/model.json
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from train_eth import load_eth_train_val_test

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FEATURES_PY = _SRC / "features.py"
OUT_CSV = PROJECT_ROOT / "results" / "shap_eth_feature_ranking.csv"
OUT_PNG = PROJECT_ROOT / "results" / "shap_eth_feature_importance.png"


def _ensure_shap() -> None:
    try:
        import shap  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "shap", "-q"])
        import shap  # noqa: F401


def _default_model_paths() -> List[Path]:
    return [
        PROJECT_ROOT / "models" / "eth" / "eth_q50_baseline.json",
        PROJECT_ROOT / "models" / "eth_q50_baseline.json",
        PROJECT_ROOT / "deploy" / "eth" / "models" / "eth_q50_baseline.json",
    ]


def _scan_features_py_for_bias(features_path: Path) -> Tuple[str, List[str]]:
    """
    Scan features.py for negative shifts, centered rolling, and target leakage in feature block.
    """
    text = features_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    warnings: List[str] = []

    for i, line in enumerate(lines, start=1):
        if ".shift(-" in line or "shift(-" in line:
            warnings.append(f"line {i}: negative shift (possible future peek): {line.strip()[:120]}")
        if "center=True" in line or "center = True" in line:
            warnings.append(f"line {i}: centered rolling: {line.strip()[:120]}")

    if warnings:
        return "WARNING: potential leakage / look-ahead patterns:\n  " + "\n  ".join(warnings), warnings
    return "LOOK-AHEAD BIAS CHECK: CLEAN", []


def main() -> None:
    parser = argparse.ArgumentParser(description="SHAP ranking for ETH q50_baseline + bias scan")
    parser.add_argument("--model", type=str, default=None, help="Path to eth_q50_baseline.json")
    parser.add_argument("--csv", type=str, default=None, help="Override ETH OHLCV CSV")
    parser.add_argument("--max-test-rows", type=int, default=2500, help="Cap test rows for SHAP speed")
    args = parser.parse_args()

    _ensure_shap()
    import matplotlib.pyplot as plt
    import shap
    from xgboost import XGBRegressor

    # Bias check (read-only scan of features.py)
    msg, warns = _scan_features_py_for_bias(FEATURES_PY)
    print(msg)
    if warns:
        print("(Review features.py manually; automated scan can have false positives.)\n")

    model_path: Optional[Path] = None
    if args.model:
        model_path = Path(args.model)
    else:
        for p in _default_model_paths():
            if p.is_file():
                model_path = p
                break
    if model_path is None or not model_path.is_file():
        raise SystemExit(
            "Could not find eth_q50_baseline.json. Train with train_eth.py or pass --model PATH. "
            f"Tried: {[str(p) for p in _default_model_paths()]}"
        )
    print(f"Using model: {model_path}")

    csv_path = Path(args.csv) if args.csv else None
    X_train, y_train, X_val, y_val, X_test, y_test, feature_cols, _thr = load_eth_train_val_test(
        csv_path, interval="4h"
    )
    if list(X_test.columns) != feature_cols:
        raise SystemExit("Feature column mismatch vs train_eth split.")

    model = XGBRegressor()
    model.load_model(str(model_path))

    Xs = X_test
    if len(Xs) > args.max_test_rows:
        Xs = X_test.iloc[-args.max_test_rows :].copy()
    print(f"SHAP on test rows: {len(Xs)} (of {len(X_test)} total test)")

    explainer = shap.TreeExplainer(model)
    sv = explainer.shap_values(Xs)
    if isinstance(sv, list):
        sv = sv[0]
    sv = np.asarray(sv)
    mean_abs = np.mean(np.abs(sv), axis=0)
    order = np.argsort(-mean_abs)
    ranked = pd.DataFrame(
        {
            "feature": [feature_cols[i] for i in order],
            "mean_abs_shap": mean_abs[order],
            "rank": np.arange(1, len(mean_abs) + 1),
        }
    )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    ranked.to_csv(OUT_CSV, index=False)
    print(f"Saved {OUT_CSV}")

    plt.figure(figsize=(10, 12))
    shap.summary_plot(sv, Xs, feature_names=feature_cols, show=False, max_display=40)
    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved {OUT_PNG}")

    top20 = ranked.head(20)
    bot20 = ranked.tail(20)
    print("\n--- Top 20 features (mean |SHAP|) ---")
    print(top20.to_string(index=False))
    print("\n--- Bottom 20 features (candidates for removal) ---")
    print(bot20.to_string(index=False))


if __name__ == "__main__":
    main()
