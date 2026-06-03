"""
Register the best trained XGBoost model to MLflow Unity Catalog on Databricks.

Prerequisites in `.env`:
  DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
  DATABRICKS_TOKEN=dapi...

Usage:
  python src/register_model.py --model ../models/xgb_q50_baseline.json
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

PROJECT_ROOT = Path(__file__).resolve().parents[1]

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None  # type: ignore

from config import INTERVAL_DEFAULT, normalize_interval


def main() -> None:
    if load_dotenv:
        load_dotenv(PROJECT_ROOT / ".env")

    host = os.environ.get("DATABRICKS_HOST", "").strip()
    token = os.environ.get("DATABRICKS_TOKEN", "").strip()
    if not host or not token:
        print("Set DATABRICKS_HOST and DATABRICKS_TOKEN in .env or environment.")
        sys.exit(1)

    os.environ["DATABRICKS_HOST"] = host
    os.environ["DATABRICKS_TOKEN"] = token

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--model",
        type=str,
        default=str(PROJECT_ROOT / "models" / "xgb_q50_baseline.json"),
        help="Path to XGBoost JSON model",
    )
    parser.add_argument(
        "--registered-name",
        type=str,
        default="crypto_trading.gold.btc_close_1hr",
    )
    parser.add_argument(
        "--interval",
        type=str,
        default=INTERVAL_DEFAULT,
        help="Must match training data (1h or 4h); used for input_example shape only",
    )
    args = parser.parse_args()

    model_path = Path(args.model)
    if not model_path.is_file():
        print(f"Model file not found: {model_path}")
        sys.exit(1)

    import mlflow
    from xgboost import XGBRegressor

    from data_loader import load_train_val_test

    _iv = normalize_interval(args.interval)

    mlflow.set_tracking_uri("databricks")
    mlflow.set_registry_uri("databricks-uc")

    X_train, _, _, _, _, _, _ = load_train_val_test(interval=_iv)
    example = X_train.iloc[:1]

    booster = XGBRegressor()
    booster.load_model(str(model_path))

    with mlflow.start_run(run_name="local_register_btc_close"):
        info = mlflow.xgboost.log_model(
            booster,
            artifact_path="model_close",
            registered_model_name=args.registered_name,
            input_example=example,
        )

    print("Registered model:", args.registered_name)
    uri = getattr(info, "model_uri", None)
    if uri:
        print("Model URI:", uri)
    try:
        import mlflow.tracking

        client = mlflow.tracking.MlflowClient()
        vers = client.get_latest_versions(args.registered_name)
        if vers:
            print("Latest version:", vers[0].version)
    except Exception as e:
        print("Version lookup skipped:", e)


if __name__ == "__main__":
    main()
