# Local Crypto Model Training

Open-source workspace for **4-hour crypto return prediction** (XGBoost `q50_lowreg`, 75 technical features), **live inference on a VPS** (`prediction_models/`), **macro-feature R&D** (`macro-features/`), and the **documentation / results** library (`documentation/`).

Use this file as the **single entry point** when opening the repo in **Cursor** (paste into chat, or `@README.md`).

---

## For Cursor / AI assistants

**Repo root** = `Local_Model_Training/` (all commands below assume `cd` here unless noted).

| Question | Where to look |
|----------|----------------|
| What is deployed / READY? | [`documentation/LOCAL_TRAINING_STATUS.md`](documentation/LOCAL_TRAINING_STATUS.md) |
| Coin smoke / walk-forward history | [`documentation/COIN_SCREENING_RESULTS.md`](documentation/COIN_SCREENING_RESULTS.md) |
| Live HC trade metrics | [`documentation/results_analysis.md`](documentation/results_analysis.md) |
| Deploy a new asset to VPS | [`documentation/DEPLOYMENT_CHECKLIST.md`](documentation/DEPLOYMENT_CHECKLIST.md) |
| Trading rules (50/50 split, DCA) | [`documentation/OPTIMAL_STRATEGY.md`](documentation/OPTIMAL_STRATEGY.md) |
| Package model for production | [`.cursor/skills/package-cil-models/SKILL.md`](.cursor/skills/package-cil-models/SKILL.md) |
| Refresh results doc from Supabase | [`.cursor/skills/update-results-analysis/SKILL.md`](.cursor/skills/update-results-analysis/SKILL.md) |
| Interactive doc dashboard | [`documentation/index.html`](documentation/index.html) (open in browser) |

**Conventions:** `q50_lowreg` = deployed XGBoost median quantile, low regularization. **4h** bars from **1h** Kraken OHLCV. **HC** = high conviction = `|predicted %| ≥ threshold_pct` in asset `config.json`. **PF** = profit factor, **DA** = directional accuracy.

**Do not commit:** `.env`, `.env.txt`, `Kraken_OHLCVT/`, `*.csv`, `btc-model/models/*`, `btc-model/results/*`, `macro-features/data/raw/*`, `LOCAL_TRAINING_CONTEXT/`.

---

## Architecture

```mermaid
flowchart LR
  subgraph local [Local machine]
    K[Kraken_OHLCVT CSVs]
    T[btc-model/src train_*]
    M[btc-model/models]
    D[btc-model/deploy]
  end
  subgraph vps [VPS production]
    P[prediction_models/predict_*]
    B[prediction_models/backfill_*]
    E[prediction_models/enrich_*]
  end
  subgraph cloud [Supabase]
    Pred["{asset}_predictions"]
    Cand["{asset}_candles_1hr"]
  end
  subgraph docs [documentation/]
    RA[results_analysis.md]
    U[update_results_analysis_supabase.py]
  end
  K --> T --> M
  M --> D
  M --> P
  P --> Pred
  B --> Cand
  P --> Cand
  Pred --> U --> RA
  E --> Pred
```

| Path | Role |
|------|------|
| [`btc-model/`](btc-model/) | Train XGBoost (and optional LSTM/Transformer) on 1h→4h data; walk-forward; smoke batches |
| [`btc-model/deploy/`](btc-model/deploy/) | Per-asset deploy bundles (config + JSON models) for ETH, SOL, DOT, MATIC, … |
| [`prediction_models/`](prediction_models/) | **Production** inference: predict / backfill / enrich → Supabase |
| [`macro-features/`](macro-features/) | **Separate** 1D+ macro R&D (FRED, Fear&Greed, CoinGecko); not live 4h pipeline |
| [`documentation/`](documentation/) | Strategy, status, screening, live results — source of truth for humans + AI |
| [`.cursor/skills/`](.cursor/skills/) | Agent workflows: package VPS models, sync results |

---

## First-time setup

### 1. Clone and secrets

```bash
git clone https://github.com/besniksylajdataeng-blip/local_crypto_model_training.git
cd local_crypto_model_training
copy .env.example .env    # Windows: copy; Unix: cp
```

Edit **repo-root** `.env`:

```env
SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
SUPABASE_KEY=YOUR_SERVICE_ROLE_OR_ANON_KEY
```

Windows saved `.env.txt` by mistake? Run:

```bash
python btc-model/src/normalize_dotenv.py
```

Optional (macro only): `macro-features/.env` with `FRED_API_KEY=...`  
Optional (Databricks register): `btc-model/.env` with `DATABRICKS_HOST`, `DATABRICKS_TOKEN`

### 2. Training environment (`btc-model`)

```bash
cd btc-model
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cu124   # GPU optional
pip install supabase python-dotenv   # Supabase scripts from repo root
```

### 3. Market data (local training)

Place Kraken 1h CSVs under (gitignored):

```text
btc-model/Kraken_OHLCVT/master_q4/{ASSET}USD_60.csv
```

Headerless columns: `time_unix, open, high, low, close, volume, trades`.

For BTC 1h baseline only: `btc-model/data/btcusdt_history_1hr_candles.csv`.

### 4. Macro R&D (isolated venv)

```bash
cd macro-features
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python src/test_all_sources.py
```

---

## Workflows (by task)

### A. Smoke-test a new coin (10 trials)

From repo root, with CSV present:

```bash
cd btc-model
python src/train_asset.py --asset FIL --csv Kraken_OHLCVT/master_q4/FILUSD_60.csv --trials 10 --experiments q50_baseline q50_lowreg
```

Batch many coins: `python src/smoke_batch_all.py` (updates `documentation/COIN_SCREENING_RESULTS.md` when configured).

Enumerate untested: `python src/enumerate_untested.py`.

### B. Full walk-forward / 200-trial training

Asset-specific scripts (examples):

```bash
python src/train_eth.py
python src/walk_forward_eth.py
python src/train_sol.py
python src/walk_forward_sol.py
```

Generic: `train_asset.py` + `walk_forward_asset.py --asset TAG`.

Results land in `btc-model/results/` (gitignored). Promote winners to `btc-model/models/{asset}_q50_lowreg.json`.

### C. High-conviction threshold (for deploy config)

```bash
cd btc-model
python src/compute_high_conviction_threshold.py --asset FIL --csv Kraken_OHLCVT/master_q4/FILUSD_60.csv --variant q50_lowreg
```

Read `results/high_conviction_FIL_4h_q50_lowreg.json` → `high_conviction_threshold_abs_pred` → `threshold_pct` in config.

### D. Package model for VPS (`prediction_models/`)

Follow [`.cursor/skills/package-cil-models/SKILL.md`](.cursor/skills/package-cil-models/SKILL.md) or slash command **package-cil-models**.

Summary:

1. Copy `btc-model/models/{slug}_q50_lowreg.json` → `prediction_models/models/{slug}/models/`
2. Write `config.json` + `README.md` (see existing FIL/SNX/CHZ folders)
3. Add thin wrappers: `predict_{slug}.py`, `backfill_{slug}_candles.py`, `enrich_{slug}_actuals.py`
4. Verify: `cd prediction_models && python verify_packaging.py`
5. Cron template: [`prediction_models/cron_new_models.txt`](prediction_models/cron_new_models.txt)

**VPS:** No local CSV tree — run **backfill** first so `{slug}_candles_1hr` has enough 1h history for 75-feature warmup, then **predict** every 4h, **enrich** hourly.

### E. Run inference locally (dry-run)

```bash
# From repo root, .env loaded automatically via runtime_env
python prediction_models/predict_fil.py
python prediction_models/backfill_fil_candles.py
python prediction_models/enrich_fil_actuals.py
```

Shared logic: `predict_asset.py`, `backfill_asset.py`, `enrich_asset.py`, `features.py` (must match `btc-model/src/features.py`).

### F. Refresh live results documentation

```bash
python btc-model/src/update_results_analysis_supabase.py
```

Updates header, executive summary, and raw table in [`documentation/results_analysis.md`](documentation/results_analysis.md). Leaves **Time to Print** section manual.

Optional stricter gate (wait 24h after signal):

```bash
set RESULTS_MIN_SIGNAL_AGE_HOURS=24
python btc-model/src/update_results_analysis_supabase.py
```

Cursor: slash **update-results** or skill **update-results-analysis**.

### G. Deploy bundles in `btc-model/deploy/`

Self-contained per-asset folders (config + model JSON + README) for ETH (two-stage regime), SOL, DOT, MATIC — useful for mirrors or non-VPS deploys. See each `btc-model/deploy/{asset}/README.md`.

---

## Key scripts reference

| Script | Purpose |
|--------|---------|
| `btc-model/src/features.py` | **75 features** — must stay in sync with `prediction_models/features.py` |
| `btc-model/src/train_xgb.py` | BTC 1h XGBoost + Optuna |
| `btc-model/src/train_asset.py` | Generic 4h asset training |
| `btc-model/src/walk_forward_*.py` | Walk-forward validation |
| `btc-model/src/update_results_analysis_supabase.py` | Supabase → `results_analysis.md` |
| `btc-model/src/high_conviction_threshold.py` | HC threshold helper |
| `prediction_models/verify_packaging.py` | Validate VPS package layout |
| `prediction_models/seed_supabase_candles.py` | Seed candle tables (ops) |
| `macro-features/src/train_1d_macro_smoke.py` | 1D macro XGB smoke (experimental) |

---

## Documentation library

Full index: [`documentation/README.md`](documentation/README.md).

| File | Use when |
|------|----------|
| `LOCAL_TRAINING_STATUS.md` | Timeline, deployed/READY roster, cron |
| `COIN_SCREENING_RESULTS.md` | Every coin tested + PF/DA/verdict |
| `results_analysis.md` | HC trades: MAE, MFE, TTP, print rate |
| `DEPLOYMENT_CHECKLIST.md` | Ship new model to VPS + Supabase |
| `OPTIMAL_STRATEGY.md` | Live strategy spec |
| `BOT_STATUS.md` | Trading bot MVP / BYDFi |
| `MACRO_MODEL_STATUS.md` | 1D macro workstream (paused) |
| `index.html` | Searchable dashboard of all of the above |

After training or deploy milestones, update relevant docs + `index.html` arrays (project policy).

---

## Cursor integration

| Slash command | Skill | Action |
|---------------|-------|--------|
| `update-results` | `update-results-analysis` | Run Supabase sync → `results_analysis.md` |
| `package-cil-models` | `package-cil-models` | Package `btc-model` winner → `prediction_models/` |

Rules of thumb for agents:

- **Repo root** for Supabase scripts and `.env`.
- **Never** invent metrics; read Supabase or local `results/`.
- **Feature parity** before any production change: diff `btc-model/src/features.py` vs `prediction_models/features.py`.
- **Redact** VPS IPs/hostnames in docs (`YOUR_VPS_IP` placeholders).
- **Git:** do not commit `.env` or large CSVs; models in `prediction_models/models/*/models/*.json` are intended to be public.

---

## Supabase schema (per asset)

Typical tables (lowercase asset slug):

- `{slug}_predictions` — 4h predictions, `is_high_conviction`, `predicted_change_pct`, etc.
- `{slug}_candles_1hr` — hourly OHLCV for backfill + MAE/MFE windows

BTC may use `btc_predictions` / shared patterns; see deployed asset READMEs.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `Missing SUPABASE_URL` | Create repo-root `.env` from `.env.example` |
| Predict fails on VPS | Run `backfill_{slug}_candles.py`; need ~12k 1h rows for feature warmup |
| Features mismatch | Sync `features.py` between `btc-model` and `prediction_models` |
| `update_results` skips rows | No candles yet, or set `RESULTS_MIN_SIGNAL_AGE_HOURS` lower |
| Windows `.env.txt` | `python btc-model/src/normalize_dotenv.py` |
| Git tries to add CSVs | Check root `.gitignore`; data stays local |

---

## License & data

- **Code / models / docs:** published for research and reuse; check GitHub repo license settings.
- **Kraken OHLCVT:** download separately; not included in git.
- **API keys:** your own Supabase, FRED, Databricks, exchange keys — never in git.

---

## Quick links

- **GitHub:** [github.com/besniksylajdataeng-blip/local_crypto_model_training](https://github.com/besniksylajdataeng-blip/local_crypto_model_training)
- **btc-model training:** [`btc-model/README.md`](btc-model/README.md)
- **VPS inference:** [`prediction_models/README.md`](prediction_models/README.md)
- **Macro R&D:** [`macro-features/README.md`](macro-features/README.md)
