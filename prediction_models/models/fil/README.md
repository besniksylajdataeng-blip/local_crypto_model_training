# FIL deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | Storage |
| **Kraken spot** | `FILUSD` |
| **Model** | `models/fil_q50_lowreg.json` |
| **High-conviction threshold** | `0.842%` — training signal / HC tier (see `btc-model/results/high_conviction_FIL_4h_q50_lowreg.json` when generated) |
| **Walk-forward (200t)** | 5/6 ROBUST, avg PF **1.55** |
| **Features** | v1_75features (`features.engineer_features`, `bar_hours=4`) |
| **Supabase** | `fil_predictions`, `fil_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_fil.py` — Kraken → 4h → XGB → `fil_predictions`
- `backfill_fil_candles.py` — Kraken 1h → `fil_candles_1hr`
- `enrich_fil_actuals.py` — next-bar actuals / errors

Round-trip fee in config: **0.04%** (maker), for PnL logic only.
