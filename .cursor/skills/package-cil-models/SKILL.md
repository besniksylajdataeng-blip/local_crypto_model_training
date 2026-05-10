---
name: package-cil-models
description: >-
  Packages trained q50_lowreg XGBoost models for CIL VPS under prediction_models/: per-asset
  config.json, models/*.json, README, predict/backfill/enrich wrappers, cron snippet, verify_packaging.py,
  git commit/push. Use when the user asks to deploy new coins to production, package models for the VPS,
  add FIL/SNX-style pipelines, refresh prediction_models, or runs slash command package-cil-models.
---

# Package models for CIL VPS (`prediction_models/`)

## Goal

Ship **one asset = one folder** under **`prediction_models/models/{slug}/`** (`slug` lowercase), plus shared scripts at **`prediction_models/`**, aligned with live ETH/SOL/DOT/POL patterns documented in **`documentation/DEPLOYMENT_CHECKLIST.md`** and **`documentation/LOCAL_TRAINING_STATUS.md`**.

Reference implementation and conventions: **`prediction_models/README.md`**, **`prediction_models/verify_packaging.py`**, **`prediction_models/cron_new_models.txt`**.

## Prerequisites

- **`btc-model/models/{slug}_q50_lowreg.json`** exists (trained, READY).
- **Kraken spot pair** `PAIRUSD` confirmed (e.g. `FILUSD`, `POLUSD` uses `POLUSD`).
- **Walk-forward** label + **avg PF** for README/config (from training docs or user).
- **`high_conviction_*` threshold**: run from repo root:
  ```bash
  cd btc-model
  python src/compute_high_conviction_threshold.py --asset TAG --csv Kraken_OHLCVT/master_q4/TAGUSD_60.csv --variant q50_lowreg
  ```
  Read **`high_conviction_threshold_abs_pred`** from **`btc-model/results/high_conviction_{TAG}_4h_q50_lowreg.json`** → maps to **`threshold_pct`** in deploy `config.json`.  
  Optional wrapper (if present): **`btc-model/src/high_conviction_threshold.py --asset TAG --variant q50_lowreg`**.

## Per-asset folder layout

```
prediction_models/models/{slug}/
  config.json
  README.md
  models/{slug}_q50_lowreg.json   # copy from btc-model/models/
```

## `config.json` fields (required)

Mirror existing assets; include at minimum:

- **`asset`** (uppercase), **`pair`** / **`kraken_pair`** (`TAGUSD`)
- **`model_variant`**: `q50_lowreg`
- **`model_path`**: `models/{slug}_q50_lowreg.json`
- **`threshold_pct`**: from HC JSON (90th pct `|pred|` on test)
- **`timeframe`**: `4h`
- **`features_version`**: `v1_75features`
- **`walk_forward_score`**, **`walk_forward_avg_pf`**
- **`deployed_date`**: ISO date (UTC calendar day is fine)
- **`supabase_table_predictions`**: `{slug}_predictions`
- **`supabase_table_candles`**: `{slug}_candles_1hr`
- **`round_trip_fee_pct`**: `0.04` (typical maker RT)

## Scripts (do not duplicate logic)

- **Shared:** **`prediction_models/predict_asset.py`**, **`backfill_asset.py`**, **`enrich_asset.py`**, **`features.py`**, **`data_loader.py`**, **`kraken_io.py`**, **`csv_ohlc.py`**, **`runtime_env.py`**
- **Thin wrappers** (must be **lowercase** `predict_{slug}.py`, `backfill_{slug}_candles.py`, `enrich_{slug}_actuals.py` for Linux): prepend **`prediction_models/`** to `sys.path` then `from predict_asset import main` / etc. and **`main("{slug}")`**.

On **Windows**, if Git tracks mixed-case names, fix index with two-step **`git mv`** (via unique temp name) so GitHub/Linux see lowercase paths only.

## Inference / ops behaviour (critical)

- **`predict_*`** needs **long 1h history** for 75-feature warmup (`vol_percentile_720`, etc.).
- **Dev:** if **`Kraken_OHLCVT/master_q4/{PAIR}_60.csv`** exists, **`csv_ohlc.tail_headerless_kraken_60`** supplies tail history; always merge latest **Kraken** hourly slice.
- **VPS:** no CSV tree — **`backfill_*_candles.py`** must populate **`{slug}_candles_1hr`** first; predict merges **Supabase candles + Kraken tip**.
- **`.env`** at **repo root**: `SUPABASE_URL`, `SUPABASE_KEY` for live writes and enrich.

## Cron

Append lines to **`prediction_models/cron_new_models.txt`** (or VPS crontab) using the repo’s pattern: working dir **`/var/www/crypto-innovate-labs`**, python **`/var/www/crypto-innovate-labs/venv/bin/python`**, scripts **`prediction_models/predict_{slug}.py`**, logs **`/var/log/cil/`**. Stagger minutes across assets if many pipelines share the same host.

## Verify

```bash
cd prediction_models
python verify_packaging.py
```

Optionally **`python predict_{slug}.py --dry-run`** on a machine with `Kraken_OHLCVT` + model present (Supabase upsert skipped).

## Git

Typical isolated commit:

```bash
git add prediction_models/
git commit -m "Deploy package: ASSET_A, ASSET_B, ... (N new models)"
git push origin main
```

Use the user’s remote/branch if different. Large `*_q50_lowreg.json` files are included unless you adopt Git LFS.

## After packaging

- Remind: **Supabase migrations** for `{slug}_predictions` / `{slug}_candles_1hr` if tables do not exist yet (see checklist doc).
- Print a **summary table**: Asset | Pair | threshold_pct | WF score.
