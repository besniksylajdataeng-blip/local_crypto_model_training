# FLOW deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | L1 / NFT (Dapper) |
| **Kraken spot** | `FLOWUSD` |
| **Model** | `models/flow_q50_lowreg.json` |
| **High-conviction threshold** | `0.8497855782508851%` — 90th percentile `\|pred\|` on test (`btc-model/results/high_conviction_FLOW_4h_q50_lowreg.json`) |
| **Walk-forward (200t)** | 5/6 ROBUST, avg PF **1.374** |
| **Features** | v1_75features |
| **Supabase** | `flow_predictions`, `flow_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_flow.py`
- `backfill_flow_candles.py`
- `enrich_flow_actuals.py`

Round-trip fee in config: **0.04%**.
