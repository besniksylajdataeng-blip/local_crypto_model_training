---
name: update-results-analysis
description: >-
  Runs incremental Supabase sync into documentation/results_analysis.md (high-conviction
  predictions, MAE/MFE/TTP from hourly candles). Use when the user asks to update results
  analysis, refresh results_analysis, sync HC predictions, merge Supabase into results_analysis.md,
  or runs slash command update-results.
---

# Update results analysis (Supabase → markdown)

## Goal

Refresh **`documentation/results_analysis.md`** using **`btc-model/src/update_results_analysis_supabase.py`** (parses existing table watermark, fetches newer `_predictions` rows from Supabase, merges metrics, rewrites header + executive block + raw table; leaves **## Time to Print** and below unchanged unless edited elsewhere).

## Steps

1. **Working directory:** repo root (`Local_Model_Training`).
2. **Credentials:** `SUPABASE_URL` and `SUPABASE_KEY` in repo-root `.env`, or `.env.txt` (run `python btc-model/src/normalize_dotenv.py` if only `.env.txt` exists).
3. **Run:**
   ```bash
   python btc-model/src/update_results_analysis_supabase.py
   ```
4. **Report:** Paste script stdout (counts for merged/skipped rows). If merge count is 0, explain skips (`below min signal age`, `no candles/metrics`) from the output.
5. **Optional env:** `RESULTS_MIN_SIGNAL_AGE_HOURS` — default **0** merges as soon as candles exist; set **`24`** to wait a full day before documenting new signals (stricter gate).

## After a successful merge

- Summarize new rows (asset, UTC time, printed ✅/❌, TTP if present).
- If the user asked to publish docs: stage **`documentation/results_analysis.md`** (and related docs only), commit with a clear message, push per their remote workflow (e.g. `cil-documentation`).

## Failures

- Missing URL/key → point to `.env` setup and `normalize_dotenv.py`.
- Supabase table/API errors → surface stderr; do not invent metrics.
