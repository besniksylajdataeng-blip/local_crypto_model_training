# Update results analysis from Supabase

Follow the project skill **update-results-analysis** (`.cursor/skills/update-results-analysis/SKILL.md`).

1. From repo root, run:

   `python btc-model/src/update_results_analysis_supabase.py`

2. Ensure `.env` has `SUPABASE_URL` and `SUPABASE_KEY` (or normalize from `.env.txt` via `python btc-model/src/normalize_dotenv.py`).

3. Report stdout: legacy row count, watermark, candidates, **New live rows merged**, skips.

4. If rows merged, briefly note changes to `documentation/results_analysis.md` (trade count, newest dates, print/TTP highlights).

5. Only commit/push if the user explicitly asks.
