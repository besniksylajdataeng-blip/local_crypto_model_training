# ETH deployment package (XGBoost)

Bundle for wiring into CryptoInnovateLabs. Prediction scripts live elsewhere; this folder is **models + config + meta** only.

## What’s included

| Path | Purpose |
|------|--------|
| `config.json` | Asset, Kraken pair, bar size, signal threshold %, fee, candle history length, and per-model entries. |
| `models/eth_q50_baseline.json` | Single **XGBoost** model: quantile regression at α=0.5 (`reg:quantileerror`). |
| `models/eth_two_stage_4h_regime_high.json` | **High-vol** regime booster (quantile 0.5), used when `vol_24h` is above the split. |
| `models/eth_two_stage_4h_regime_low.json` | **Low-vol** regime booster (quantile 0.5), used when `vol_24h` is at or below the split. |
| `meta/eth_two_stage_meta_4h.json` | Regime split: `threshold_vol_24h` (median of `vol_24h` on **training** data at fit time), plus `horizon` and `asset`. |

There is **no** single file named `eth_two_stage_vol_regime.json`. The two-stage **experiment** is implemented as **two** `.json` boosters plus **one** meta JSON (see training code: `run_two_stage_regime` in `train_xgb.py` / `train_eth.py`).

## How two-stage inference works (step by step)

1. Build the **same 75 features** as training (`engineer_features(df, bar_hours=4)`), including **`vol_24h`** on the latest row (or each row in a batch).
2. Read **`vol_split_threshold`** from `config.json` (must match `threshold_vol_24h` in `meta/eth_two_stage_meta_4h.json`).
3. Load both boosters with XGBoost’s native loader (same as baseline).
4. For the current feature row:
   - If **`vol_24h` > `vol_split_threshold`** → predict with **`eth_two_stage_4h_regime_high.json`**.
   - Else → predict with **`eth_two_stage_4h_regime_low.json`**.
5. Output is **next-bar % return** in the same units as training (aligned with `evaluate.py` / backtest).
6. Apply **trading / signal logic** using **`threshold_pct`** and **`fee_round_trip_pct`** from `config.json` (same semantics as `evaluate.evaluate_model`).

No `.pkl`, no classifier head, and no third “meta-model” beyond the JSON that stores the scalar split—unlike the **hybrid** experiment, which uses pickle; that model is **not** part of this package.

## Deployment constants (from the ETH runs)

| Setting | Value |
|--------|--------|
| **Kraken pair** | `XETHZUSD` |
| **Bar size** | 4h (`bar_hours`: 4) |
| **Signal threshold** (`threshold_pct`) | **0.681751641641215** (% points, median \|next 4h return\| on train+val — see `xgb_experiments_eth_4h.json`) |
| **Round-trip fee** | **0.04** (% points) |
| **Vol regime split** (`vol_24h`) | **1.2487192132598723** (from `meta/eth_two_stage_meta_4h.json`; training median on `vol_24h`) |

## Hyperparameters

`results/xgb_experiments_eth_4h.json` stores **evaluation metrics** (PF, PnL, etc.), not the Optuna-selected XGBoost hyperparameters. Those are **serialized inside** each `models/*.json` XGBoost export.

## Gotchas vs BTC

- **Threshold**: BTC pipelines often use the fixed default in `config.py` (e.g. 0.12% for 4h). ETH here uses a **data-derived** `threshold_pct` (must stay in sync with your evaluator).
- **Two-stage artifacts**: BTC `train_xgb` writes `two_stage_4h_regime_high.json` / `low.json` under `models/`; ETH uses the **`eth_*`** names in this package—same logic, different filenames.
- **Feature parity**: Routing depends on **`vol_24h`** matching training feature engineering exactly (same `bar_hours`, same CSV resampling to 4h).

## Package layout (verify before copy)

```
deploy/eth/
  README.md
  config.json
  meta/
    eth_two_stage_meta_4h.json
  models/
    eth_q50_baseline.json
    eth_two_stage_4h_regime_high.json
    eth_two_stage_4h_regime_low.json
```
