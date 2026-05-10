# KNC deployment package (q50_lowreg)

| Field | Value |
|-------|-------|
| **Sector** | DeFi DEX (Kyber) |
| **Kraken spot** | `KNCUSD` |
| **Model** | `models/knc_q50_lowreg.json` |
| **High-conviction threshold** | `1.08145467042923%` — 90th percentile `\|pred\|` on test (`btc-model/results/high_conviction_KNC_4h_q50_lowreg.json`) |
| **Walk-forward (200t)** | 6/6 ROBUST, avg PF **2.402** |
| **Features** | v1_75features |
| **Supabase** | `knc_predictions`, `knc_candles_1hr` |
| **Package date** | 2026-05-10 |

## Scripts (`prediction_models/`)

- `predict_knc.py`
- `backfill_knc_candles.py`
- `enrich_knc_actuals.py`

Round-trip fee in config: **0.04%**.
