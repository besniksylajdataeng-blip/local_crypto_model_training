# EOS deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | L1 (legacy) |
| **Kraken spot** | `EOSUSD` |
| **Model** | `models/eos_q50_lowreg.json` |
| **High-conviction threshold** | `0.7201349139213562%` — 90th percentile `\|pred\|` on test (`btc-model/results/high_conviction_EOS_4h_q50_lowreg.json`) |
| **Walk-forward (200t)** | 5/5 ROBUST, avg PF **1.336** |
| **Features** | v1_75features |
| **Supabase** | `eos_predictions`, `eos_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_eos.py`
- `backfill_eos_candles.py`
- `enrich_eos_actuals.py`

Round-trip fee in config: **0.04%**.
