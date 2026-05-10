# SNX deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | DeFi / Synthetics |
| **Kraken spot** | `SNXUSD` |
| **Model** | `models/snx_q50_lowreg.json` |
| **High-conviction threshold** | `1.347%` |
| **Walk-forward (200t)** | 6/6 ROBUST, avg PF **1.452** |
| **Features** | v1_75features |
| **Supabase** | `snx_predictions`, `snx_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_snx.py`
- `backfill_snx_candles.py`
- `enrich_snx_actuals.py`

Round-trip fee in config: **0.04%**.
