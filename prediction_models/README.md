# Prediction models (CIL VPS)

Single-file **XGBoost JSON** (`q50_lowreg`) per asset, shared **75-feature** pipeline (`features.py`), Kraken **1h → 4h** resample, Supabase **predictions + candles** tables.

See each `models/{asset}/README.md` and `models/{asset}/config.json`.

**VPS:** There is no `Kraken_OHLCVT/` tree on the server — run **`backfill_*_candles.py`** first so `*_candles_1hr` holds thousands of hourly rows. **`predict_*`** merges Supabase history with the latest Kraken hourly slice. Dev machines with `Kraken_OHLCVT/master_q4/{PAIR}_60.csv` use the trailing ~12k rows of that file as extra context (dry-runs work offline aside from the Kraken tip).

## Dependencies

```bash
pip install pandas numpy ta xgboost supabase python-dotenv
```

Place `.env` at **repo root** (`SUPABASE_URL`, `SUPABASE_KEY`).

## Verify package

```bash
cd prediction_models
python verify_packaging.py
```

## Threshold helper (training repo)

```bash
cd btc-model
python src/high_conviction_threshold.py --asset EOS --variant q50_lowreg
```

Writes `btc-model/results/high_conviction_{ASSET}_4h_q50_lowreg.json` with `high_conviction_threshold_abs_pred` (use as `threshold_pct` in deploy config).
