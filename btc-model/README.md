# BTC hourly return model — local training (RTX 4090)

Trains a single-output model: **next-hour close return in %** for BTC/USDT 1h candles, with **75 features** aligned to `MODEL_CONTEXT.md` (production parity).

## Layout

- `data/btcusdt_history_1hr_candles.csv` — export from Databricks (`ORDER BY date ASC`) or compatible OHLCV CSV
- `src/features.py` — 75 features (must match production notebooks)
- `src/data_loader.py` — load, cast, chronological 80/10/10 split
- `src/evaluate.py` — direction, PnL, profit factor, compression
- `src/train_xgb.py` — GPU XGBoost + Optuna experiments
- `src/train_lstm.py` — PyTorch LSTM sequences
- `src/train_transformer.py` — temporal Transformer
- `src/train_ensemble.py` — averages / weighted / Ridge stacking
- `src/finalize_report.py` — merge metrics → `results/comparison.csv`, `comparison.png`, `best_model_report.md`
- `src/register_model.py` — push winning **XGBoost** model to Unity Catalog (`crypto_trading.gold.btc_close_1hr`)
- `models/` — saved `.json` / `.pt` / `.pkl`
- `results/` — metrics and plots

## Setup (Windows or WSL2)

```bash
cd btc-model
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
# PyTorch with CUDA (adjust index URL to your CUDA version):
pip install torch --index-url https://download.pytorch.org/whl/cu124
```

Place `btcusdt_history_1hr_candles.csv` under `data/` (strings for OHLCV are cast in code).

## Run order

1. **XGBoost** (fast iteration, GPU):  
   `python src/train_xgb.py --trials 200`  
   Smoke: `python src/train_xgb.py --quick`

2. **LSTM**:  
   `python src/train_lstm.py --trials 50`

3. **Transformer**:  
   `python src/train_transformer.py --trials 50`

4. **Ensemble** (after artifacts exist in `models/`):  
   `python src/train_ensemble.py`

5. **Report**:  
   `python src/finalize_report.py`

6. **Register** (optional): set `DATABRICKS_HOST` and `DATABRICKS_TOKEN` in `.env`, then:  
   `python src/register_model.py --model models/xgb_q50_baseline.json`

## Feature parity

If production Databricks notebooks use different formulas for any of the 75 columns, copy the **exact** notebook definitions into `src/features.py` before deploying a model.

## Metrics

All models are scored with `evaluate.evaluate_model()` (directional accuracy, trade stats after 0.05% threshold, 0.04% round-trip fee, compression vs actual return std).
