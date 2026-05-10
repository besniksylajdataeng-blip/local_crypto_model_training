# Package models for CIL VPS

Follow the project skill **package-cil-models** (`.cursor/skills/package-cil-models/SKILL.md`).

1. Confirm **`btc-model/models/{slug}_q50_lowreg.json`** and Kraken **`TAGUSD`** for each new asset.
2. For each asset, compute HC threshold:
   `cd btc-model && python src/compute_high_conviction_threshold.py --asset TAG --csv Kraken_OHLCVT/master_q4/TAGUSD_60.csv --variant q50_lowreg`
   Map **`high_conviction_threshold_abs_pred`** → **`threshold_pct`** in **`prediction_models/models/{slug}/config.json`**.
3. Create **`prediction_models/models/{slug}/`** with **`config.json`**, **`README.md`**, copy model into **`models/{slug}_q50_lowreg.json`**.
4. Add wrappers **`predict_{slug}.py`**, **`backfill_{slug}_candles.py`**, **`enrich_{slug}_actuals.py`** (lowercase; path bootstrap + `main("{slug}")`).
5. Update **`prediction_models/cron_new_models.txt`**.
6. Run **`python prediction_models/verify_packaging.py`**.
7. **`git add prediction_models/`**, commit with deploy message, **`git push`** — report the commit hash.

Do not use mixed-case wrapper filenames in Git (Linux VPS).
