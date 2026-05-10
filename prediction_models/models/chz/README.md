# CHZ deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | Sports / fan tokens |
| **Kraken spot** | `CHZUSD` |
| **Model** | `models/chz_q50_lowreg.json` |
| **High-conviction threshold** | `0.576%` |
| **Walk-forward (200t)** | 6/6 ROBUST, avg PF **1.291** |
| **Features** | v1_75features |
| **Supabase** | `chz_predictions`, `chz_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_chz.py`
- `backfill_chz_candles.py`
- `enrich_chz_actuals.py`

Round-trip fee in config: **0.04%**.
