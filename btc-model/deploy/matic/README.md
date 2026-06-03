# MATIC deployment package (q50 low regularization)

Single XGBoost JSON model (**q50_lowreg**, quantile **0.50**, low regularization).

## Kraken

- **Pair:** `MATICUSD` (see `kraken_pair` in `config.json`).

## Threshold

- **threshold_pct:** `0.9407678446737178` (same as `results/xgb_experiments_MATIC_4h.json` for `matic_q50_lowreg`).

## Validation

- **Walk-forward:** 5/5 windows profitable (**ROBUST**), average PF **1.253** (`results/walk_forward_MATIC_4h.json`).
- **Holdout (full training eval):** PF **1.213**, **257** trades, **15.5%** trade rate (`matic_q50_lowreg` in `results/xgb_experiments_MATIC_4h.json`).
- **Sweep:** 6/7 experiments profitable at 200 trials.

## Contents

| Path | Purpose |
|------|---------|
| `config.json` | Asset, Kraken pair, 4h bars, **threshold** (%), fee, `n_candles`, model path |
| `models/matic_q50_lowreg.json` | Trained XGBoost model (single JSON booster) |

## Inference

1. Build the same feature columns as training (`engineer_features` on 4h OHLCV with `bar_hours=4`).
2. Load the model with XGBoost (`Booster` or `XGBRegressor` + `load_model`).
3. Predict **next-bar return in percent** (same target as training).
4. Apply **threshold_pct**: **|prediction| ≥ threshold_pct** → directional signal; else **NO_TRADE** (map sign of prediction to **LONG** / **SHORT** per your convention).

**Single-model deployment** (not A/B, not two-stage)—same pattern as SOL and DOT packages.

## Note

MATIC has a **higher trade rate** than other walk-forward **ROBUST** models in this repo (~**15%** vs ~**2–5%**); expect **more signals per month** for the same threshold rule.
