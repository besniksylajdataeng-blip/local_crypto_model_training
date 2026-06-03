# Results Analysis — Live Supabase Update Flow

> Reference this file whenever you need to pull live prediction results from Supabase, calculate actuals (TTP, MAE, MFE, direction accuracy), and update `documentation/results_analysis.md`. Run this flow after any new trades have completed (24hr+ since last high-conviction signal fired).

---

## Prerequisites

1. An `.env` file exists in the project root (`Local_Model_Training/.env`) with:
```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-or-service-role-key
```

2. Install dependencies if not present:
```bash
pip install supabase python-dotenv pandas
```

3. **Windows `.env`:** If Explorer shows `.env` as “Text Document,” Notepad may have created **` .env.txt`**. Run **`python btc-model/src/normalize_dotenv.py`** to emit a real UTF-8 `.env`, or save from VS Code/Cursor as “All files” named `.env`.

---

## Implemented automation (preferred)

Run from **`Local_Model_Training`** root:

```bash
python btc-model/src/update_results_analysis_supabase.py
```

Behavior:

- **Watermark:** Only queries predictions with `prediction_time` **strictly greater than** the latest time already in the Raw Data table (so each run only pulls **new** signals since your last documented trade).
- **24 hours:** Still required **per row** before computing MAE/MFE/TTP (need a full post-signal candle window). That is **not** “increment in 24-hour chunks”; young rows are left for the next run.
- **Preserves narrative:** Replaces only the **title**, **Executive Summary**, and **Raw Data** sections through the closing `---` before **`## Time to Print (TTP) Analysis`**. Everything below (TTP distribution, scenarios, SQL appendix, etc.) is left unchanged — refresh those manually or extend the script if needed.
- **Fallback:** If Supabase returns no rows (wrong project URL, missing `*_predictions` tables, or key cannot read schema), the script **still rebuilds** the header + Raw Data from the existing markdown so formatting stays consistent.

**Credentials:** Use **`SUPABASE_URL`** from the project where **`eth_predictions`**, **`sol_predictions`**, etc. actually exist. Prefer **`service_role`** JWT for **`SUPABASE_KEY`** unless `anon` + RLS allow reads.

---

## Step 1: Pull All High-Conviction Predictions

Connect to Supabase and query every high-conviction prediction across all deployed assets.

```python
import os
from dotenv import load_dotenv
from supabase import create_client
import pandas as pd
from datetime import datetime, timedelta

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")
supabase = create_client(url, key)

ASSETS = ["eth", "sol", "dot", "pol", "fil", "snx", "chz", "zec", "eos", "flow", "knc"]

all_predictions = []
for asset in ASSETS:
    table = f"{asset}_predictions"
    try:
        resp = supabase.table(table).select("*").eq("is_high_conviction", True).order("prediction_time", desc=False).execute()
        for row in resp.data:
            row["asset"] = asset.upper()
        all_predictions.extend(resp.data)
    except Exception as e:
        print(f"Skipping {asset}: {e}")

df_preds = pd.DataFrame(all_predictions)
print(f"Total high-conviction predictions: {len(df_preds)}")
print(df_preds[["asset", "prediction_time", "predicted_change_pct"]].to_string())
```

---

## Step 2: Pull Candle Data for Each Prediction

For each prediction, pull 24 hours of subsequent 1hr candles to calculate actuals. Note the schema difference:
- **BTC, ETH:** use `date` column (ISO string)
- **SOL, DOT, POL, and all newer assets:** use `time_unix` column (integer, needs `to_timestamp()` in SQL or direct integer comparison)

```python
def get_candles_after(asset, prediction_time_str, hours=24):
    """Get 1hr candles for `hours` after prediction_time."""
    table = f"{asset.lower()}_candles_1hr"
    pred_dt = pd.to_datetime(prediction_time_str)
    end_dt = pred_dt + timedelta(hours=hours)
    
    # Try time_unix first (newer tables), fall back to date
    try:
        pred_unix = int(pred_dt.timestamp())
        end_unix = int(end_dt.timestamp())
        resp = supabase.table(table).select("*").gte("time_unix", pred_unix).lte("time_unix", end_unix).order("time_unix", desc=False).execute()
        if resp.data:
            df = pd.DataFrame(resp.data)
            df["timestamp"] = pd.to_datetime(df["time_unix"], unit="s")
            return df
    except:
        pass
    
    # Fallback: date column
    resp = supabase.table(table).select("*").gte("date", prediction_time_str).lte("date", end_dt.isoformat()).order("date", desc=False).execute()
    df = pd.DataFrame(resp.data)
    if "date" in df.columns:
        df["timestamp"] = pd.to_datetime(df["date"])
    return df
```

---

## Step 3: Calculate Metrics for Each Trade

For each high-conviction prediction, calculate:

| Metric | Definition |
|--------|-----------|
| **Entry Price** | Close of the candle at prediction_time (or open of next candle) |
| **Direction** | LONG if predicted_change_pct > 0, SHORT if < 0 |
| **Actual Change %** | (price at 4hr mark - entry) / entry * 100 * direction_multiplier |
| **Direction Correct** | Did price move in predicted direction within 4hr candle? |
| **TTP (Time to Print)** | Hours until price first reaches the predicted target. If never reached in 24hr, TTP = null (did not print) |
| **MAE (Max Adverse Excursion)** | Worst drawdown against position during the 24hr window. For LONG: (lowest_low - entry) / entry * 100. For SHORT: (highest_high - entry) / entry * -100 |
| **MFE (Max Favorable Excursion)** | Best unrealized profit during 24hr window. For LONG: (highest_high - entry) / entry * 100. For SHORT: (lowest_low - entry) / entry * -100 |
| **Print** | Did price reach predicted target within 24hr? (yes/no) |
| **-3% SL Survival** | Did MAE stay above -3%? (yes = survived, no = would have been stopped out) |

```python
def calculate_trade_metrics(pred_row, candles_df):
    """Calculate all metrics for a single prediction."""
    if candles_df.empty or len(candles_df) < 1:
        return None
    
    entry_price = candles_df.iloc[0]["open"]  # Open of first candle after signal
    predicted_pct = pred_row["predicted_change_pct"]
    direction = "LONG" if predicted_pct > 0 else "SHORT"
    dir_mult = 1 if direction == "LONG" else -1
    
    target_price = entry_price * (1 + predicted_pct / 100)
    
    # 4hr actual (use 4th candle close if available)
    if len(candles_df) >= 4:
        price_4hr = candles_df.iloc[3]["close"]
        actual_change_pct = (price_4hr - entry_price) / entry_price * 100
    else:
        actual_change_pct = None
    
    # Direction correct
    direction_correct = (actual_change_pct * dir_mult > 0) if actual_change_pct else None
    
    # MAE and MFE over full 24hr window
    if direction == "LONG":
        mae = (candles_df["low"].min() - entry_price) / entry_price * 100
        mfe = (candles_df["high"].max() - entry_price) / entry_price * 100
    else:
        mae = (candles_df["high"].max() - entry_price) / entry_price * -100
        mfe = (candles_df["low"].min() - entry_price) / entry_price * -100
    
    # TTP: first hour where price crosses target
    ttp_hours = None
    for i, candle in candles_df.iterrows():
        if direction == "LONG" and candle["high"] >= target_price:
            ttp_hours = (candle["timestamp"] - candles_df.iloc[0]["timestamp"]).total_seconds() / 3600
            break
        elif direction == "SHORT" and candle["low"] <= target_price:
            ttp_hours = (candle["timestamp"] - candles_df.iloc[0]["timestamp"]).total_seconds() / 3600
            break
    
    printed = ttp_hours is not None
    sl_survival = mae > -3.0  # Survived -3% stop loss
    
    return {
        "asset": pred_row["asset"],
        "prediction_time": pred_row["prediction_time"],
        "direction": direction,
        "predicted_pct": predicted_pct,
        "entry_price": entry_price,
        "target_price": target_price,
        "actual_change_pct": actual_change_pct,
        "direction_correct": direction_correct,
        "ttp_hours": ttp_hours,
        "mae_pct": mae,
        "mfe_pct": mfe,
        "printed": printed,
        "sl_3pct_survived": sl_survival,
    }
```

---

## Step 4: Run All Calculations

```python
results = []
for _, pred in df_preds.iterrows():
    candles = get_candles_after(pred["asset"], pred["prediction_time"], hours=24)
    metrics = calculate_trade_metrics(pred, candles)
    if metrics:
        results.append(metrics)

df_results = pd.DataFrame(results)
print(f"\nProcessed {len(df_results)} trades")
```

---

## Step 5: Generate Summary Statistics

```python
# Overall stats
total_trades = len(df_results)
non_btc = df_results[df_results["asset"] != "BTC"]
printed = df_results["printed"].sum()
print_rate = printed / total_trades * 100

direction_correct_count = df_results["direction_correct"].sum()
direction_accuracy = direction_correct_count / df_results["direction_correct"].notna().sum() * 100

sl_survived = df_results["sl_3pct_survived"].sum()
sl_survival_rate = sl_survived / total_trades * 100

median_ttp = df_results[df_results["printed"]]["ttp_hours"].median()
mean_mae = df_results["mae_pct"].mean()
mean_mfe = df_results["mfe_pct"].mean()

print(f"""
=== EXECUTIVE SUMMARY ===
Total HC trades: {total_trades}
Non-BTC trades: {len(non_btc)}
Print rate: {printed}/{total_trades} = {print_rate:.1f}%
4hr Direction accuracy (non-BTC): {direction_accuracy:.1f}%
-3% SL survival: {sl_survived}/{total_trades} = {sl_survival_rate:.1f}%
Median TTP: {median_ttp:.1f} hours
Mean MAE: {mean_mae:.2f}%
Mean MFE: {mean_mfe:.2f}%
""")

# Per-asset breakdown
print("\n=== PER-ASSET BREAKDOWN ===")
asset_summary = df_results.groupby("asset").agg(
    trades=("asset", "count"),
    printed=("printed", "sum"),
    direction_acc=("direction_correct", "mean"),
    median_ttp=("ttp_hours", "median"),
    mean_mae=("mae_pct", "mean"),
    mean_mfe=("mfe_pct", "mean"),
    sl_survived=("sl_3pct_survived", "sum"),
).round(2)
print(asset_summary.to_string())
```

---

## Step 6: Generate Raw Data Table for results_analysis.md

```python
# Format the raw data table for markdown
print("\n| # | Date | Asset | Direction | Predicted % | Actual 4hr % | Dir Correct | TTP (hrs) | MAE % | MFE % | Printed | -3% SL |")
print("|---|------|-------|-----------|-------------|-------------|-------------|-----------|-------|-------|---------|--------|")
for i, row in df_results.iterrows():
    actual = f"{row['actual_change_pct']:+.2f}%" if row['actual_change_pct'] else "N/A"
    dir_correct = "YES" if row["direction_correct"] else "NO"
    ttp = f"{row['ttp_hours']:.1f}" if row["ttp_hours"] else "—"
    printed_str = "YES" if row["printed"] else "NO"
    sl_str = "YES" if row["sl_3pct_survived"] else "NO"
    print(f"| {i+1} | {row['prediction_time'][:10]} | {row['asset']} | {row['direction']} | {row['predicted_pct']:+.2f}% | {actual} | {dir_correct} | {ttp} | {row['mae_pct']:.2f}% | {row['mfe_pct']:.2f}% | {printed_str} | {sl_str} |")
```

---

## Step 7: Update results_analysis.md

Take ALL the output from steps 5 and 6 and update `documentation/results_analysis.md` with:

1. **Update the header date range** (e.g., "April 2 – May 10, 2026")
2. **Update Executive Summary** with new totals (print rate, direction accuracy, SL survival, median TTP)
3. **Replace the raw data table** with the full current dataset
4. **Update per-asset breakdown** table
5. **Recalculate strategy scenarios** using updated MFE data:
   - TP at predicted: sum of `predicted_pct` for printed trades (capped)
   - 50/50 Scale-Out: half rides to candle close (use `actual_change_pct`), half TPs at target
   - DCA -2% + TP at target: trades where MAE < -2% get improved entry by ~1%
   - DCA -2% + ride overshoots: DCA entry improvement + use MFE as exit
6. **Update TTP analysis** — median, mean, distribution
7. **Update MAE/MFE analysis** — which trades breached -3%, worst MAE, best MFE
8. **Verify counts** — make sure total trades, non-BTC trades, and all percentages are internally consistent

After updating, commit + push to the GitHub documentation repo:
```bash
cd documentation/
git add results_analysis.md
git commit -m "Results analysis update: {N} trades through {latest_date}"
git push
```

---

## Rules

- **Exclude BTC** from all strategy calculations (BTC model is deprecated for trading)
- **Include BTC** in the raw data table for completeness (mark with note)
- If a prediction is less than 24hr old, SKIP IT (not enough candle data to calculate TTP/print)
- Round all percentages to 2 decimal places
- TTP in hours to 1 decimal place
- If `predicted_change_pct` or candle data is missing/null, skip that trade and note it
- The entry price is the OPEN of the first 1hr candle AFTER `prediction_time` (this represents a market order fill at signal fire)
- For strategy calculations, assume 10x isolated margin, 0.04% round-trip fee, $1,000 starting bankroll compounding

---

## Quick Reference — Supabase Table Schemas

### {asset}_predictions
| Column | Type | Notes |
|--------|------|-------|
| prediction_time | timestamp | When the prediction was made (UTC) |
| predicted_change_pct | float | Predicted 4hr price change (positive = up) |
| signal_magnitude_pct | float | Absolute value of prediction |
| is_high_conviction | boolean | True if signal > threshold |
| direction_correct | boolean | May be pre-filled or null |
| model_run_id | text | Which model version produced this |

### {asset}_candles_1hr
| Column | Type | Notes |
|--------|------|-------|
| time_unix | bigint | Unix timestamp (SOL/DOT/POL/new assets) |
| date | text | ISO date string (BTC/ETH legacy) |
| open | float | Candle open price |
| high | float | Candle high |
| low | float | Candle low |
| close | float | Candle close |
| volume | float | Volume |

### Currently deployed assets with Supabase tables:
- eth_predictions, eth_candles_1hr
- sol_predictions, sol_candles_1hr
- dot_predictions, dot_candles_1hr
- pol_predictions, pol_candles_1hr

### Tables to create for new models (when deployed):
- fil_predictions, fil_candles_1hr
- snx_predictions, snx_candles_1hr
- chz_predictions, chz_candles_1hr
- zec_predictions, zec_candles_1hr
- eos_predictions, eos_candles_1hr
- flow_predictions, flow_candles_1hr
- knc_predictions, knc_candles_1hr
