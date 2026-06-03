# SOL deployment package (q50 low regularization)

## Contents

| Path | Purpose |
|------|---------|
| `config.json` | Kraken pair, 4h horizon, **signal threshold** (%), fee, path to the model |
| `models/sol_q50_lowreg.json` | Trained XGBoost model (single file, JSON booster dump) |

## Inference (single model)

1. Build the same **75 feature columns** and order as training (`engineer_features` on 4h OHLCV with `bar_hours=4`).
2. Load the model with XGBoost (`Booster` or `XGBRegressor` + `load_model`).
3. Predict **next-bar return in percent** (same target as training).
4. Apply the **signal rule** from `config.json`: trade (or take directional action) when **|prediction| ≥ signal_threshold_pct** (and apply `round_trip_fee_pct` in your PnL logic as needed).

No second stage, no classifier/regressor hybrid, no `.pkl`, no meta JSON—**one row in, one prediction out**.

## Kraken

- **Pair (spot):** `SOL/USD` (see `kraken_spot_pair` in `config.json`).

## Threshold

- **signal_threshold_pct:** `1.0526315789473717`  
  (median absolute next-bar return on train+val from the SOL 4h training run; see `results/xgb_experiments_sol_4h.json`.)

## vs a typical ETH-style deployment

- **ETH** may ship two-stage, hybrid, or A/B artifacts—**this package is only** `sol_q50_lowreg.json` **plus** `config.json`.
- Copy this folder as-is into CryptoInnovateLabs; wire inference to your feature pipeline and threshold.
