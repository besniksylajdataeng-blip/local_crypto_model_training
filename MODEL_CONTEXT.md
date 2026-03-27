# MODEL_CONTEXT — BTC Hourly Prediction Model

This document describes the complete model architecture, training history, approaches tried, and how to train locally. Give this file to Cursor or another AI to continue model development.

---

## 1. Mission

We're building an hourly BTC/USD price prediction model for CryptoInnovateLabs.com. The model predicts the next hour's close price (as a % return), and a signal filter converts that into a trade action (LONG, SHORT, or NO TRADE). Predictions flow through an orchestrator pipeline: Databricks (training + inference) → Supabase (storage) → Next.js dashboard (display).

The goal is to achieve **>55% directional accuracy on actionable trades** with meaningful prediction magnitude so the signal filter actually triggers LONG/SHORT signals instead of perpetual NO TRADE.

---

## 2. Current Model (v3 — Quantile Q50)

The production model is an XGBoost quantile regressor (Q50 / median) trained on 75 BTC-only features. It predicts the next-hour close return as a percentage.

- **Model type:** XGBoost with `objective: reg:quantileerror`, `quantile_alpha: 0.50`
- **Registered at:** `crypto_trading.gold.btc_close_1hr` version 3 in MLflow Unity Catalog
- **Features:** 75 (BTC-only, no ETH)
- **Training samples:** 25,120 (80/10/10 train/val/test split, chronological)
- **MLflow run ID:** `98b8051e7dda4357a4d048c520fe475e`

### v3 Test Set Results
- Directional accuracy (all): 54.1%
- Directional accuracy (trades above threshold): 56.3%
- Win rate (with 0.04% maker fees): 54.3%
- Prediction std: 0.0520% (vs 0.58% actual return std)
- Compression ratio: 11.2x
- Predictions above 0.05% threshold: 28.8% (904 of 3,141)
- Profit factor: 0.92 (slightly net-negative after fees)
- Total PnL on test set: -17.19%

### Open/High/Low Models (v2 — Regression)
The close model drives the trade_action. The other 3 models are standard XGBoost regression (v2) and remain unchanged:
- `crypto_trading.gold.btc_open_1hr` v2
- `crypto_trading.gold.btc_high_1hr` v2
- `crypto_trading.gold.btc_low_1hr` v2

---

## 3. Model Version History

### v1 — XGBoost Regression with ETH Features (91 features)
- Included 16 ETH cross-asset features (ETH/BTC ratio, correlation, divergence, etc.)
- Problem: ETH candle data went stale (5 days behind), causing `dropna()` to cut off recent BTC data
- Result: predictions were 5 days old even with fresh BTC data
- **Retired:** ETH removed entirely from pipeline

### v2 — XGBoost Regression BTC-Only (75 features)
- Removed all ETH features, BTC-only
- Optuna tuning (100 trials), exponential decay sample weighting (half-life 8760h / 365 days)
- Close model: 52.7% dir acc, MAE 0.4056%
- **Problem:** Predictions compressed to near-zero (std 0.027% vs 0.58% actual). Signal filter threshold of 0.05% was almost never crossed. Every prediction was "NO TRADE."
- Root cause: MSE/MAE loss rewards predicting the mean (~0%), which minimizes error on noisy data but produces no actionable signals.

### v3 — Quantile Regression Q50 (75 features) ← CURRENT
- Switched from `reg:squarederror` to `reg:quantileerror` with `quantile_alpha=0.50`
- Optuna tuning (30 trials)
- Compression improved from 21.9x → 11.2x
- Predictions above threshold: 7.2% → 28.8%
- Trade dir accuracy: 48.9% → 56.3%
- Win rate with fees: 48.5% → 54.3%
- Still net-negative PnL (PF=0.92), but now produces real LONG/SHORT signals

---

## 4. Approaches Tried (BTC Model Tuning Notebook)

All approaches used the same 75 features, same train/val/test split (80/10/10 chronological).

### Approach 1: Hybrid Classification + Calibrated Regression
- Separate XGBoost binary classifier (up/down, `binary:logistic`) + XGBoost regressor
- Classifier gives P(up) with confidence, regressor gives magnitude
- Combined signal: `(2 * P(up) - 1) * |regression_pred| * scale_factor`
- Scale factor calibrates magnitude to match actual return volatility
- Optuna: 50 trials for classifier + 50 trials for regressor
- **Results:**
  - Dir accuracy: 54.5% (all), 55.8% (trades)
  - Pred std: 0.0878% — best spread of all approaches
  - Compression: 6.7x (best)
  - Trades: 819/3141 (26.1%)
  - Win rate: 53.6%, PF: 0.91, PnL: -19.75%

### Approach 2: Quantile Regression Q50 ← WINNER (registered as v3)
- XGBoost with `reg:quantileerror`, trained at Q25, Q50, Q75
- Q50 is the primary prediction; Q25/Q75 define uncertainty band
- High-conviction filter: when Q25 and Q75 both agree on direction
- Optuna: 30 trials per quantile (90 total)
- **Results:**
  - Dir accuracy: 54.1% (all), 56.3% (trades) — best trade accuracy
  - Pred std: 0.0520%
  - Compression: 11.2x
  - Trades: 904/3141 (28.8%) — most trades
  - Win rate: 54.3% (best), PF: 0.92, PnL: -17.19% (best)
  - Q25/Q75 high-conviction: 0% (uncertainty band always spans zero — not useful yet)

### Approach 3: Directional Asymmetric Loss
- Custom XGBoost objective: 3x penalty for wrong-direction predictions
- Uses `xgb.train()` with custom `obj` function instead of sklearn API
- Optuna: 50 trials
- **Results:**
  - Dir accuracy: 50.4% — worse than baseline (essentially random)
  - Pred std: 0.0401%, compression: 14.6x
  - Trades: 167/3141 (5.3%) — barely any signals
  - Win rate: 47.3%, PF: 0.76, PnL: -15.77%
  - **Verdict:** The asymmetric penalty destabilized learning. Not viable.

### Comparison Summary

| Metric                | Current v2 | Hybrid     | Quantile   | Asymmetric |
|-----------------------|------------|------------|------------|------------|
| Dir Acc (all)         | 52.8%      | 54.5%      | 54.1%      | 50.4%      |
| Dir Acc (trades)      | 48.9%      | 55.8%      | **56.3%**  | 49.1%      |
| Pred Std              | 0.0267%    | **0.0878%**| 0.0520%    | 0.0401%    |
| Compression           | 21.9x      | **6.7x**   | 11.2x      | 14.6x      |
| Trades (of 3141)      | 227        | 819        | **904**    | 167        |
| Win Rate (w/fees)     | 48.5%      | 53.6%      | **54.3%**  | 47.3%      |
| Avg Return/Trade      | -0.1073%   | -0.0241%   | **-0.0190%**| -0.0945%  |
| Total PnL             | -24.36%    | -19.75%    | **-17.19%**| -15.77%    |
| Profit Factor         | 0.74       | 0.91       | **0.92**   | 0.76       |

---

## 5. Data Source

### BTC Candles
- **Databricks table:** `crypto_trading.btcusdt.btcusdt_history_1hr_candles`
- **Rows:** ~34,900 hourly candles (April 2022 – present)
- **Source:** Kraken REST API (`XBTUSD` pair)
- **Columns:** `date` (timestamp), `open`, `high`, `low`, `close`, `Volume_BTC`, `Volume_USDT` (all stored as STRING in Databricks, cast to DOUBLE at load time)
- **Refresh:** `ingestion_btc_usdt.py` runs locally, queries Kraken for missing candles, appends to Databricks via SQL connector

### For Local Training
Export the candles as CSV:
```sql
-- Run in Databricks SQL or a notebook
SELECT * FROM crypto_trading.btcusdt.btcusdt_history_1hr_candles ORDER BY date ASC
```
Save as `btcusdt_history_1hr_candles.csv` in your local project directory. The columns are all STRING type — cast to float/timestamp in pandas.

---

## 6. Feature Engineering (75 Features)

All features are computed from the BTC OHLCV candles. No external data (ETH was removed). Features are designed to be scale-independent (ratios, percentages, z-scores) so they work across different price regimes.

### Feature Groups

**1. Technical Indicators (12 features)**
- SMA/EMA at windows [7, 14, 24, 48, 168] — dropped after computing ratios
- RSI (14, 24)
- MACD (macd, signal, diff)
- Bollinger Bands (upper, lower, width, pct)
- ATR (14)
- Stochastic Oscillator (K, D)

**2. Normalized Price Features (16 features)**
- `close_to_sma_{window}` and `close_to_ema_{window}` for windows [7, 14, 24, 48, 168] — price relative to moving average
- Z-scores at 24h and 168h windows
- Candle body %, upper/lower shadow %, range %, range position, ATR %

**3. Multi-Scale Momentum (16 features)**
- Returns at lags [1, 2, 3, 4, 6, 8, 12, 24, 48, 72, 168] hours
- Return acceleration (1h, 3h, 24h)
- Momentum divergence (short vs long)

**4. Volatility Regime (7 features)**
- Absolute 1h return, 24h rolling std, 168h rolling std
- Vol ratio (24h/168h), vol percentile (720h window), vol of vol
- Parkinson volatility estimator (24h rolling)

**5. Volume-Price Features (11 features)**
- Volume SMA 24, volume ratio, volume z-score
- Volume-weighted return (1h and 24h sum)
- Price-up/vol-up divergence indicators

**6. Streak / Sequential (6 features)**
- Up streak, down streak, net streak
- Win rate at [6, 12, 24] hour windows

**7. Time Features (7 features)**
- Hour, day of week, is_weekend
- Cyclical encoding: sin/cos for hour (24h period) and day of week (7d period)

### Dropped Columns
Raw price columns (open, high, low, close, volume_btc, volume_usdt, candle_range) and all raw SMA/EMA values are dropped before training. These are non-stationary and would cause the model to learn spurious price-level relationships.

### Target Variable
- `target_close_ret = (next_close / current_close - 1) * 100`
- This is the percentage return of the next hour's close relative to the current close
- Positive = price went up, negative = price went down

### Train/Val/Test Split
- Chronological (no shuffle — this is time series)
- 80% train / 10% val / 10% test
- ~25,120 train / ~3,140 val / ~3,141 test samples

---

## 7. Signal Filter Logic

The signal filter converts the raw prediction into a trade action:

```
predicted_change_pct = model.predict(features)  # e.g., +0.12%
signal_magnitude = abs(predicted_change_pct)     # 0.12%
SIGNAL_THRESHOLD = 0.05                         # minimum to trade
MAKER_FEE_RT = 0.04                             # round-trip fee (2 × 0.02%)

if signal_magnitude >= SIGNAL_THRESHOLD:
    trade_action = 'LONG' if predicted_change_pct > 0 else 'SHORT'
else:
    trade_action = 'NO TRADE'

signal_to_fee_ratio = signal_magnitude / MAKER_FEE_RT  # higher = more edge
is_high_conviction = signal_magnitude >= SIGNAL_THRESHOLD
```

The 0.05% threshold was chosen based on backtesting — it filters out noise while keeping enough trades. The 0.04% maker fee is the round-trip cost on ByDFi (0.02% each way).

---

## 8. Production Pipeline

### Prediction Flow
1. **Orchestrator** (`run_prediction_cycle.py`) runs locally every hour
2. **Step 1:** Ingests new BTC candles from Kraken → Databricks
3. **Step 2:** Backfills Supabase candles from Kraken
4. **Duplicate check:** If Gold table already has prediction for latest candle, skip notebook
5. **Step 3:** Triggers production notebook via Databricks Jobs API
6. **Step 4:** Reads latest prediction from Gold table via SQL API
7. **Step 5:** Upserts prediction to Supabase `btc_predictions`
8. **Step 6:** Enriches past predictions with actuals (joins on `prediction_time = candle.date`)

### Production Notebook (BTC Prediction - Production)
- **ID:** 512370170945986
- **8 cells:** pip install → restart → load candles → 75 features → load 4 models from MLflow → predict + signal filter → save to Gold table
- **Runtime:** ~30 seconds on serverless compute
- **Models loaded:** Latest version from Unity Catalog (currently close=v3, open/high/low=v2)

### Enrichment Columns (added by orchestrator Step 6)
After each hour's candle closes, the orchestrator matches predictions with actuals:
- `actual_open`, `actual_high`, `actual_low`, `actual_close` — real OHLC from `btc_candles_1hr`
- `prediction_error_pct` = `(predicted_close - actual_close) / actual_close * 100`
- `direction_correct` = did predicted and actual move the same direction relative to `current_close`

---

## 9. What Needs Improvement

### Near-Term (Model Accuracy)
1. **Profit factor still below 1.0** — the model wins 54.3% of trades but average losses are slightly larger than average wins. Need either better directional accuracy (>55%) or better magnitude calibration.
2. **Compression still high (11.2x)** — actual returns have std 0.58%, predictions only 0.052%. The model is still too conservative. The Hybrid approach had better spread (0.088%) — consider combining.
3. **No high-conviction signals from quantile band** — Q25/Q75 always span zero, meaning the uncertainty band is useless. Need wider quantile separation or different approach.

### Medium-Term (Architecture)
4. **4-hour prediction horizon** — Research notebook showed 4hr has 6.6x better signal-to-fee ratio vs 1hr. Longer horizons = bigger moves = more room over fees.
5. **Ensemble approaches** — Combine Hybrid (best spread) with Quantile (best accuracy) via weighted average or stacking.
6. **Deep learning** — LSTM or Transformer models may capture temporal dependencies that XGBoost misses. The RTX 4090 makes this feasible locally.
7. **Additional features** — Funding rates, open interest, order book imbalance, sentiment (Fear & Greed Index), on-chain metrics.

### Long-Term (Profitability)
8. **Dynamic threshold** — Instead of fixed 0.05%, adapt threshold based on current volatility regime
9. **Position sizing** — Kelly criterion or confidence-weighted sizing instead of flat bets
10. **Multi-timeframe** — Train on multiple horizons (1h, 4h, 24h) and combine signals

---

## 10. Training Locally (RTX 4090 + i9-13900K)

### Hardware
- **GPU:** NVIDIA GeForce RTX 4090 24GB VRAM
- **CPU:** 13th Gen Intel Core i9-13900K (24 cores / 32 threads)
- **RAM:** 32 GB

### Setup

```bash
# Create conda/venv environment
conda create -n btc-model python=3.11
conda activate btc-model

# Install dependencies
pip install pandas numpy xgboost scikit-learn optuna ta matplotlib
pip install xgboost  # CPU version is fine for tree models
# For GPU-accelerated XGBoost:
pip install xgboost --upgrade  # then use tree_method='gpu_hist' or device='cuda'

# For deep learning (LSTM/Transformer)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
pip install pytorch-lightning

# For MLflow (to push models back to Databricks)
pip install mlflow databricks-sdk
```

### XGBoost GPU Training
With the RTX 4090, use `device='cuda'` in XGBoost params:
```python
params = {
    'objective': 'reg:quantileerror',
    'quantile_alpha': 0.50,
    'device': 'cuda',        # <-- GPU acceleration
    'tree_method': 'hist',   # GPU-compatible
    'max_depth': 6,
    'learning_rate': 0.01,
    'n_estimators': 500,
    # ... other params from Optuna
}
```
XGBoost on GPU is ~5-10x faster than CPU for this dataset size. Optuna trials that take 3 min on Databricks serverless will take ~20-30 seconds locally.

### Loading the Data Locally

Option 1 — Export CSV from Databricks:
```python
import pandas as pd

df_all = pd.read_csv('btcusdt_history_1hr_candles.csv')
df_all['date'] = pd.to_datetime(df_all['date'])
df_all = df_all.set_index('date').sort_index()

# Cast string columns to float (Databricks stores as STRING)
for col in ['open', 'high', 'low', 'close', 'Volume_BTC', 'Volume_USDT']:
    df_all[col] = df_all[col].astype(float)

df_all = df_all.rename(columns={'Volume_BTC': 'volume_btc', 'Volume_USDT': 'volume_usdt'})
```

Option 2 — Query Databricks directly:
```python
from databricks import sql

connection = sql.connect(
    server_hostname='dbc-fd39b353-8dcc.cloud.databricks.com',
    http_path='/sql/1.0/warehouses/8ea4f1de83f52582',
    access_token='YOUR_TOKEN'
)

cursor = connection.cursor()
cursor.execute('SELECT * FROM crypto_trading.btcusdt.btcusdt_history_1hr_candles ORDER BY date')
df_all = cursor.fetchall_arrow().to_pandas()
```

### Registering Models Back to Databricks

After training locally, push the model to MLflow Unity Catalog:
```python
import mlflow
import os

os.environ['DATABRICKS_HOST'] = 'https://dbc-fd39b353-8dcc.cloud.databricks.com'
os.environ['DATABRICKS_TOKEN'] = 'YOUR_TOKEN'

mlflow.set_registry_uri('databricks-uc')
mlflow.set_tracking_uri('databricks')

with mlflow.start_run(run_name='local_training_v4'):
    mlflow.xgboost.log_model(
        model,
        artifact_path='model_close',
        signature=signature,
        input_example=X_train[:1],
        registered_model_name='crypto_trading.gold.btc_close_1hr',
    )
```
The production notebook loads the latest version automatically, so the next orchestrator run will use the new model.

### Feature Engineering Code
Copy the feature engineering code from Section 6 or from the research notebook (cell 5). The exact code is identical in:
- Research notebook: `Gold - BTC Hourly Prediction Pipeline` (ID: 3146484716745279) cell 5
- Production notebook: `BTC Prediction - Production` (ID: 512370170945986) cell 5
- Tuning notebook: `BTC Model Tuning` (ID: 397607642505283) cell 5

All three produce the same 75 features. **Do not change features without updating all three notebooks and retraining.**

---

## 11. Key Files

| File | Purpose |
|------|--------|
| `run_prediction_cycle.py` | Local orchestrator (6 steps: candles → notebook → read → push → enrich) |
| `ingestion_btc_usdt.py` | Fills BTC candle gaps: Kraken → Databricks |
| `backfill_supabase_1hr_candles.py` | Fills BTC candle gaps: Kraken → Supabase |
| `CONTEXT.md` | Backend integration guide (Supabase schema, API routes, dashboard mapping) |
| `MODEL_CONTEXT.md` | This file — model architecture, training, and local development guide |
| Research notebook (3146484716745279) | Full training + backtesting + analytics (Gold - BTC Hourly Prediction Pipeline) |
| Production notebook (512370170945986) | Lean prediction-only (BTC Prediction - Production) |
| Tuning notebook (397607642505283) | Model experiments (BTC Model Tuning) |

---

## 12. Actual Return Distribution (for reference)

Hourly BTC/USD close returns (test set, ~3,141 samples):
- Mean: -0.0125%
- Std: 0.5841%
- Min: -3.5704%
- Max: +4.1533%
- ~50.5% of hours are positive (slight bearish bias in test period)

This is what the model is trying to predict. The returns are noisy with fat tails — most hours are near zero, but occasional 2-4% moves create the trading opportunities. The challenge is distinguishing signal from noise at the 1-hour timescale.
