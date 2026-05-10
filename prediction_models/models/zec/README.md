# ZEC deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | Privacy |
| **Kraken spot** | `ZECUSD` |
| **Model** | `models/zec_q50_lowreg.json` |
| **High-conviction threshold** | `1.133%` |
| **Walk-forward (200t)** | 5/6 ROBUST, avg PF **1.384** |
| **Features** | v1_75features |
| **Supabase** | `zec_predictions`, `zec_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_zec.py`
- `backfill_zec_candles.py`
- `enrich_zec_actuals.py`

Round-trip fee in config: **0.04%**.
