# Deployment Checklist — New Model to Production

> **Doc refresh:** 2026-05-08 (initial) · **2026-05-09 (ZEC added — 4 assets to deploy)** · **2026-05-10 (EOS, FLOW, KNC added — 3 new READY models)** · **Use this for:** FIL, SNX, CHZ, ZEC this week, and every future model after.
> **Time per deploy:** ~45-60 min (faster the second time you do it). Do all four back-to-back in one sitting.
> **Related docs:** [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) · [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) · [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md)

---

## Pre-flight (do once, not per asset)

- [ ] Open SSH session to VPS: `ssh root@YOUR_VPS_IP`
- [ ] Pull latest CIL repo on VPS: `cd /var/www/crypto-innovate-labs && git pull`
- [ ] Verify cron is running: `systemctl is-active cron` → expect `active`
- [ ] Check disk: `df -h` → expect well under 70% on `/`
- [ ] Verify Supabase service role key is current (rotate if exposed in chat — see Security section in [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md))
- [ ] Confirm Kraken pair name for the new asset:
  - FIL → `FILUSD`
  - SNX → `SNXUSD`
  - CHZ → `CHZUSD`
  - ZEC → `ZECUSD`
  - EOS → `EOSUSD` *(new 2026-05-10)*
  - FLOW → `FLOWUSD` *(new 2026-05-10)*
  - KNC → `KNCUSD` *(new 2026-05-10)*

---

## Per-asset checklist (repeat 4× — once for FIL, SNX, CHZ, ZEC)

### Replace `{ASSET}` with `FIL` / `SNX` / `CHZ` / `ZEC` and `{asset}` with `fil` / `snx` / `chz` / `zec` everywhere.
### Replace `{KRAKEN_PAIR}` with `FILUSD` / `SNXUSD` / `CHZUSD` / `ZECUSD`.
### Replace `{THRESHOLD}` with `0.842` / `1.347` / `0.576` / `1.133`.

---

### Step 1 — Verify training artifacts exist locally

```powershell
cd btc-model

# These four files must exist:
ls models/{asset}_q50_lowreg.json
ls results/walk_forward_{ASSET}_4h_200t.json
ls results/walk_forward_{ASSET}_4h_200t.csv
ls results/high_conviction_{ASSET}_4h_q50_lowreg.json
```

- [ ] All four files present (FIL ✅ already, SNX ✅ already, CHZ ✅ already, **ZEC** model + 200t WF ✅, high_conviction ⏳ generate at deploy time)
- [ ] Note the **deploy threshold** from training (`signal_threshold_pct`) and the **high-conviction threshold** from `high_conviction_*` (90th-pct of `|predicted_pct|` on test set)
  - FIL: signal **0.842%**, high-conviction **0.842%** *(same — already at top of distribution)*
  - SNX: signal **1.347%**, high-conviction **1.347%**
  - CHZ: signal **0.576%**, high-conviction **0.576%**
  - **ZEC: signal 1.133% — high-conviction TBD (generate `high_conviction_ZEC_4h_q50_lowreg.json` via `compute_high_conviction_threshold.py` at deploy time; expect ~1.6-1.8% based on prediction distribution)**

---

### Step 2 — Stage the model + config in `btc-model/deploy/{asset}/`

The `deploy/` folder already has skeletons (`btc-model/deploy/{fil,snx,chz}/`).

```powershell
# Verify deploy package
ls btc-model/deploy/{asset}/
# Expected:
#   README.md
#   config.json     (kraken_pair, threshold, model file path, model_run_id)
#   models/{asset}_q50_lowreg.json
```

- [ ] `deploy/{asset}/config.json` references the correct `kraken_pair = "{KRAKEN_PAIR}"`
- [ ] `deploy/{asset}/config.json` references the correct `signal_threshold_pct = {THRESHOLD}`
- [ ] `deploy/{asset}/config.json` references `model_run_id = "{asset}_q50_lowreg"`

---

### Step 3 — Create Supabase migration

Add a new migration file in `crypto-innovate-labs/supabase/migrations/`. Use the existing 030 (MATIC) as the template.

**Example: `031_fil_prediction_tables.sql`** (then 032 for SNX, 033 for CHZ).

```sql
-- Migration 031: FIL prediction + candle tables (mirror 030/MATIC schema)

CREATE TABLE IF NOT EXISTS fil_predictions (
  id BIGSERIAL PRIMARY KEY,
  prediction_time TIMESTAMPTZ NOT NULL,
  predicted_change_pct DOUBLE PRECISION NOT NULL,
  signal_magnitude_pct DOUBLE PRECISION,
  is_high_conviction BOOLEAN DEFAULT FALSE,
  model_run_id TEXT NOT NULL DEFAULT 'fil_q50_lowreg',
  prediction_error_pct DOUBLE PRECISION,
  direction_correct BOOLEAN,
  actual_close DOUBLE PRECISION,
  predicted_close DOUBLE PRECISION,
  inserted_at TIMESTAMPTZ DEFAULT NOW(),
  CONSTRAINT fil_predictions_unique UNIQUE (prediction_time, model_run_id)
);

CREATE INDEX IF NOT EXISTS idx_fil_predictions_time ON fil_predictions (prediction_time DESC);
CREATE INDEX IF NOT EXISTS idx_fil_predictions_hc ON fil_predictions (is_high_conviction, prediction_time DESC) WHERE is_high_conviction;

CREATE TABLE IF NOT EXISTS fil_candles_1hr (
  id BIGSERIAL PRIMARY KEY,
  time_unix BIGINT NOT NULL UNIQUE,
  open DOUBLE PRECISION NOT NULL,
  high DOUBLE PRECISION NOT NULL,
  low DOUBLE PRECISION NOT NULL,
  close DOUBLE PRECISION NOT NULL,
  volume DOUBLE PRECISION NOT NULL,
  trades_count INTEGER,
  inserted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_fil_candles_time ON fil_candles_1hr (time_unix DESC);

-- RLS
ALTER TABLE fil_predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE fil_candles_1hr  ENABLE ROW LEVEL SECURITY;

-- Read access for anon (dashboard)
CREATE POLICY fil_predictions_anon_read ON fil_predictions FOR SELECT TO anon USING (true);
CREATE POLICY fil_candles_anon_read     ON fil_candles_1hr  FOR SELECT TO anon USING (true);
```

- [ ] Migration file added: `supabase/migrations/031_fil_prediction_tables.sql`
- [ ] Migration file added: `supabase/migrations/032_snx_prediction_tables.sql`
- [ ] Migration file added: `supabase/migrations/033_chz_prediction_tables.sql`
- [ ] Run migrations on Supabase (CIL CLI or Supabase Dashboard SQL editor)
- [ ] Verify tables exist in Supabase Dashboard → Table Editor

---

### Step 4 — Copy production scripts on VPS

Use the existing MATIC pipeline as the template — copy and substitute `matic`/`MATIC`/`POLUSD`.

```bash
# On VPS
cd /var/www/crypto-innovate-labs/prediction_models/

# Templates
cp predict_matic.py                predict_{asset}.py
cp backfill_matic_1hr_candles.py   backfill_{asset}_1hr_candles.py
cp enrich_matic_predictions.py     enrich_{asset}_predictions.py

# Edit each new file:
#   - matic_predictions  -> {asset}_predictions
#   - matic_candles_1hr  -> {asset}_candles_1hr
#   - matic_q50_lowreg   -> {asset}_q50_lowreg
#   - POLUSD             -> {KRAKEN_PAIR}
#   - signal threshold   -> {THRESHOLD}
#   - asset display      -> {ASSET}
```

- [ ] `predict_{asset}.py` created with correct pair / threshold / model path
- [ ] `backfill_{asset}_1hr_candles.py` created with correct pair
- [ ] `enrich_{asset}_predictions.py` created with correct pair

---

### Step 5 — Copy model artifacts to VPS

```bash
# On local machine, push model file
scp models/{asset}_q50_lowreg.json root@YOUR_VPS_IP:/var/www/crypto-innovate-labs/prediction_models/models/{asset}/models/

# On VPS, verify
ls -lh /var/www/crypto-innovate-labs/prediction_models/models/{asset}/models/{asset}_q50_lowreg.json
```

- [ ] Model file present on VPS, expected size 2-50 MB

---

### Step 6 — Dry-run the three scripts (zero writes)

Each script supports `--dry-run`. Run them in this order from the VPS prediction_models dir:

```bash
cd /var/www/crypto-innovate-labs/prediction_models/

# 1. Backfill (should report "would upsert N rows")
python backfill_{asset}_1hr_candles.py --dry-run

# 2. Predict (should print prediction + threshold + NO TRADE / TRADE)
python predict_{asset}.py --dry-run

# 3. Enrich (should report "No predictions need enrichment" since fresh table)
python enrich_{asset}_predictions.py --dry-run
```

- [ ] All three exit 0
- [ ] Predict shows a sensible `predicted_change_pct` (range -3% to +3% typical)
- [ ] Predict reports the correct threshold (`{THRESHOLD}%`)
- [ ] Backfill reports `would upsert ~720 rows` (the cold-start backfill)

---

### Step 7 — One real run (single insert)

Drop the `--dry-run` flag and run the same three scripts once each:

```bash
python backfill_{asset}_1hr_candles.py
python predict_{asset}.py
python enrich_{asset}_predictions.py
```

- [ ] Verify in Supabase: `select count(*) from {asset}_candles_1hr;` shows ~720
- [ ] Verify in Supabase: `select * from {asset}_predictions order by prediction_time desc limit 1;` shows 1 row
- [ ] Confirm `is_high_conviction` value is correct (should be `false` unless |pred| >= {THRESHOLD})
- [ ] Confirm `model_run_id = '{asset}_q50_lowreg'`

---

### Step 8 — Add cron entries

Append to root's crontab (`crontab -e` on VPS). Use the next free `:NN` minute slots so we don't collide with the existing 5 pipelines.

**Suggested slots (UTC):**

| Asset | Backfill | Predict | Enrich |
|-------|----------|---------|--------|
| FIL | `:11 * * * *` | `:12 0,4,8,12,16,20 * * *` | `:30 * * * *` |
| SNX | `:13 * * * *` | `:14 0,4,8,12,16,20 * * *` | `:32 * * * *` |
| CHZ | `:15 * * * *` | `:16 0,4,8,12,16,20 * * *` | `:34 * * * *` |

**Example crontab snippet (FIL):**

```cron
# FIL pipeline (LIVE since 2026-05-XX)
11 * * * * cd /var/www/crypto-innovate-labs/prediction_models && /var/www/crypto-innovate-labs/prediction_models/.venv/bin/python backfill_fil_1hr_candles.py >> logs/backfill_fil_1hr.log 2>&1
12 0,4,8,12,16,20 * * * cd /var/www/crypto-innovate-labs/prediction_models && /var/www/crypto-innovate-labs/prediction_models/.venv/bin/python predict_fil.py >> logs/predict_fil.log 2>&1
30 * * * * cd /var/www/crypto-innovate-labs/prediction_models && /var/www/crypto-innovate-labs/prediction_models/.venv/bin/python enrich_fil_predictions.py >> logs/enrich_fil.log 2>&1
```

- [ ] Cron entries added for {asset}
- [ ] `crontab -l` shows the three new lines for {asset}

---

### Step 9 — Wait for first scheduled run + verify

Wait until the next scheduled minute boundary, then check logs.

```bash
# Logs will appear after the cron fires
tail -f /var/www/crypto-innovate-labs/prediction_models/logs/predict_{asset}.log
tail -f /var/www/crypto-innovate-labs/prediction_models/logs/backfill_{asset}_1hr.log
tail -f /var/www/crypto-innovate-labs/prediction_models/logs/enrich_{asset}.log
```

- [ ] First scheduled `backfill_{asset}_1hr_candles.py` run completes, exit 0
- [ ] First scheduled `predict_{asset}.py` run completes, exit 0
- [ ] Supabase has a fresh `{asset}_predictions` row with the correct `prediction_time`

---

### Step 10 — Wire dashboard

Update `cryptoinnovatelabs/lib/assets.ts` (or equivalent) to register the new asset:

```typescript
{
  id: '{asset}',
  display: '{ASSET}',
  kraken_pair: '{KRAKEN_PAIR}',
  coingecko_id: '<lookup>',     // FIL = "filecoin", SNX = "havven", CHZ = "chiliz", ZEC = "zcash"
  prediction_table: '{asset}_predictions',
  candle_table: '{asset}_candles_1hr',
  model_run_id: '{asset}_q50_lowreg',
  threshold_pct: {THRESHOLD},
  high_conviction_threshold_pct: {THRESHOLD},  // adjust if different
  sector: '<Storage / DeFi-Synthetics / Sports>',
  enabled_for_trading: true,
}
```

- [ ] Asset entry added in `assets.ts`
- [ ] CoinGecko ID confirmed (test the URL: `https://api.coingecko.com/api/v3/coins/{coingecko_id}`)
- [ ] `npm run build` passes locally
- [ ] Push to git, deploy to VPS:

```bash
ssh root@YOUR_VPS_IP 'cd /var/www/crypto-innovate-labs && git pull && npm ci && npm run build && pm2 restart cil'
```

- [ ] Dashboard shows the new asset in the asset selector
- [ ] First prediction visible on the dashboard chart

---

### Step 11 — Bot config (after at least one prediction lands)

Update the BYDFi bot's tradeable asset whitelist in `hyperliquid-bot/config.py` (rename to `bydfi-bot/` per [`BOT_STATUS.md`](BOT_STATUS.md)):

```python
TRADEABLE_ASSETS = {
    "ETH": {"perp_pair": "ETH-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "SOL": {"perp_pair": "SOL-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "DOT": {"perp_pair": "DOT-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "POL": {"perp_pair": "POL-USDT", "leverage": 10, "min_pred_pct": 0.50},
    # NEW:
    "FIL": {"perp_pair": "FIL-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "SNX": {"perp_pair": "SNX-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "CHZ": {"perp_pair": "CHZ-USDT", "leverage": 10, "min_pred_pct": 0.50},
}
```

- [ ] BYDFi has a perp listing for {ASSET} with reasonable depth (verify in BYDFi UI)
- [ ] If no perp listing, set `enabled_for_trading: false` in dashboard config but leave the prediction pipeline running for backtesting / future
- [ ] Bot config updated
- [ ] Bot restarted: `systemctl restart bydfi-bot` (or whatever the service name becomes)

---

### Step 12 — Update [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md)

- [ ] Move {ASSET} from "READY TO DEPLOY" to "DEPLOYED"
- [ ] Add the `{asset}` cron block to the cron schedule section
- [ ] Update the asset score-sheet
- [ ] Add a new timeline entry: `59 ✅ {ASSET} deployed to VPS — first prediction <timestamp>`
- [ ] Commit + push changes

---

### Step 13 — Final consistency

- [ ] Update [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) — move {ASSET} from Tier 2 (READY) to Tier 1 (DEPLOYED), update the live-since date
- [ ] Run a 2-week observation period before counting on the model. Watch:
  - direction accuracy on enriched predictions
  - high-conviction frequency vs expected (FIL: low frequency, SNX: low, CHZ: very low at threshold 0.576% will fire more, ZEC: moderate at threshold 1.133% — historical ~13% trade rate at signal threshold means HC firing roughly daily)
  - any error logs in `/var/www/crypto-innovate-labs/prediction_models/logs/`

---

## Common Gotchas

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `EQuery:Invalid asset pair` | Kraken delisted or renamed the pair (cf. MATIC -> POL) | Check Kraken pair list; update `KRAKEN_PAIR` defaults in all 3 scripts; verify on https://api.kraken.com/0/public/AssetPairs |
| Predict runs but no row in Supabase | Service-role key missing/wrong | Check `/etc/environment` and the cron's `SUPABASE_SERVICE_ROLE_KEY` env var |
| `is_high_conviction` is always `false` | Threshold calculation bug | Confirm `signal_threshold_pct` matches `{THRESHOLD}` from training |
| Predict output shows `nan` for `predicted_change_pct` | Insufficient candles (< 250) | Backfill more history first, or wait for the scheduled `backfill_*` to catch up |
| Cron runs but log file is empty | `cd` in cron is not finding the venv python | Use absolute path to `.venv/bin/python` (see crontab snippet above) |
| Logs show `ImportError` | venv missing a package | `cd /var/www/crypto-innovate-labs/prediction_models && source .venv/bin/activate && pip install -r requirements.txt` |
| Dashboard doesn't show new asset | Build cache | `pm2 restart cil` and hard-refresh browser |

---

## Time Budget

- Steps 1-2 (verify training artifacts + stage deploy package): **5 min** per asset
- Step 3 (Supabase migration): **5 min** per asset (or 10 min for all 3 at once)
- Steps 4-5 (copy scripts + model): **10 min** per asset
- Steps 6-7 (dry-run + first real run): **10 min** per asset
- Steps 8-9 (cron + verify first scheduled run): **15 min** per asset (depends on schedule slot)
- Step 10 (dashboard wiring): **15 min** per asset
- Steps 11-13 (bot config + status doc updates): **10 min** per asset

**Total per asset: ~70 min** (FIL alone). Doing all three back-to-back is faster — ~3-4 hours for all 3.

**Recommendation:** do FIL first, fully end-to-end. Once the second asset (SNX) and third (CHZ) follow the same pattern, the per-asset time drops to ~30-40 min each. ZEC fourth — same recipe.

---

## Related Docs

- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — model roster + cron schedule
- [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) — verdict and metrics for FIL/SNX/CHZ/ZEC
- [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — how predictions become trades
- [`BOT_STATUS.md`](BOT_STATUS.md) — bot whitelist + BYDFi adapter
- [`SERVER_RESOURCE_NEEDS.md`](SERVER_RESOURCE_NEEDS.md) — VPS capacity is fine for 8 pipelines
