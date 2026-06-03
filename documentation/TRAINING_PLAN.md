# Training Plan — Historical Archive (BTC, March 2026)

> **STATUS: ARCHIVED** · **Doc refresh:** 2026-05-08
> This document was the original **BTC-only training plan** from March 2026, before we pivoted to the 4hr horizon and started training per-asset XGBoost models. It is preserved for context — most steps are complete, the conclusions are still valid, but the workflow has been generalized to `train_asset.py` / `walk_forward_asset.py` for any asset.
> **Current workflow:** see [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) and [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md).

---

## Hardware (still current)

- **CPU:** i9-13900K (24 cores / 32 threads)
- **GPU:** RTX 4090 24GB VRAM
- **RAM:** 32 GB

---

## What This Plan Tested (Plain English)

We were trying 3 fundamentally different approaches to the same problem: "given the last N hours of BTC data, predict the next hour's % return." This was the 1hr horizon plan. After all three approaches failed at 1hr (PF < 1.0 across the board), we pivoted to the 4hr horizon — see step 2 in [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md).

### XGBoost experiments (decision trees — CPU)

XGBoost builds thousands of small decision trees, each one correcting the mistakes of the previous ones. It sees each hour as an independent row of 75 numbers — it has NO concept of sequence or time order.

**The 4 variants we ran:**

| Experiment | What's Different | Why Try It |
|------------|------------------|------------|
| `q50_baseline` | Quantile regression (predict the median). Original production model. | Baseline — confirm features match Databricks pipeline. |
| `q50_low_reg` | Same as baseline but with less regularization. | Original was too conservative. Less regularization = bolder predictions. **This is the variant that ultimately won walk-forward on every deployed asset.** |
| `hybrid` | Two separate models: one predicts direction, one predicts magnitude. | Decouples "which way" from "how far". |
| `pseudohuber` | Different loss function (Huber loss). Robust to outlier moves. | MSE over-penalizes big misses, may produce bolder predictions. |

### LSTM (recurrent neural network — GPU)

Designed for sequences. Reads the last 24 hours as a sequence (like reading a sentence) with internal "memory."

**Why it might help:** XGBoost can't see sequences. **Why it might not:** ~6,000 rows is too few for sequence models.

### Transformer (attention network — GPU)

Tiny version of what powers ChatGPT, for time series. Looks at ALL 24 hours simultaneously and asks "which hours matter most?"

### Ensemble (combining models — CPU)

Take the top 3-5 models and combine. Three methods: simple average, weighted average, stacking.

### Realistic expectations (we got these right)

> XGBoost variants will likely produce the best results. LSTM/Transformer might add 1-2% directional accuracy IF there are exploitable temporal patterns. Ensemble will likely be the overall winner. None of these will magically jump from 54% to 70% — the noise floor on 1hr crypto is real.

**What actually happened:** all 1hr approaches failed (PF < 1.0). We pivoted to 4hr. XGBoost `q50_lowreg` with 200 Optuna trials at 4hr ended up being the workhorse. LSTM (PF 0.815) and Transformer (PF 1.032) on BTC 4hr were not competitive. Ensemble was never re-run after the 4hr pivot.

---

## The Original BTC 1hr Step-by-Step (Historical)

The original step list from this plan:

```
0. Pre-flight cleanup (~1 min)
1. XGBoost training: python src/train_xgb.py --trials 200 --experiments q50_baseline,q50_low_reg,hybrid,pseudohuber  (2-4 hrs)
2. LSTM training: python src/train_lstm.py --trials 50  (1-3 hrs, GPU)
3. Transformer training: python src/train_transformer.py --trials 50  (1-3 hrs, GPU)
4. Ensemble: python src/train_ensemble.py  (2-5 min)
5. Final report: python src/finalize_report.py  (<1 min)
6. Deploy winner: python src/register_model.py --model models/<best_model>.json  (<1 min)
Total: ~4-10 hours
```

All 6 steps were completed at 1hr (results: failure across all approaches). The 4hr pivot then re-ran step 1 only with `q50_lowreg` as the deploy candidate. From step 5 forward (ETH onward), the project moved to the per-asset `train_asset.py` workflow.

---

## What's Different Now (current workflow)

The original BTC pipeline has been generalized into per-asset scripts. To train a new asset today, the steps are:

1. **Locate the Kraken 1hr CSV** for the new asset (e.g., `Kraken_OHLCVT/master_q4/SNXUSD_60.csv`).
2. **Smoke test (10 trials, q50_lowreg only):**
   ```bash
   cd btc-model
   python src/train_asset.py --asset SNX --csv Kraken_OHLCVT/master_q4/SNXUSD_60.csv --trials 10 --experiments q50_lowreg
   ```
   Decision rule: `PF > 1.0 AND (DA > 52% OR PnL > +20%)` → promote to walk-forward.
3. **Walk-forward screening (20 trials/window, 6 windows):**
   ```bash
   python src/walk_forward_asset.py --asset SNX --csv Kraken_OHLCVT/master_q4/SNXUSD_60.csv --trials 20 --experiment q50_lowreg
   ```
   Decision rule: `>=4/6 ROBUST avg PF >= 1.0` → promote to 200-trial.
4. **200-trial single-split optimization:**
   ```bash
   python src/train_asset.py --asset SNX --csv ... --trials 200 --experiments q50_lowreg
   ```
5. **High-conviction threshold:**
   ```bash
   python src/compute_high_conviction_threshold.py --asset SNX --model models/snx_q50_lowreg.json --percentile 90
   ```
6. **200-trial walk-forward (full validation):**
   ```bash
   python src/walk_forward_asset.py --asset SNX --csv ... --trials 200 --experiment q50_lowreg
   ```
   Rename outputs `walk_forward_SNX_4h.{json,csv}` → `walk_forward_SNX_4h_200t.{json,csv}` to preserve the 20t baseline.
7. **Deploy** (see [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md)).

This is what we've now run for 4 deployed assets (ETH/SOL/DOT/POL) and 4 ready-to-deploy (FIL/SNX/CHZ/ZEC). All winners use `q50_lowreg` as the deployed variant.

---

## Why We Don't Re-Test LSTM / Transformer / Ensemble Per Asset

- LSTM/Transformer were tested only on BTC 4hr. PF was 0.815 / 1.032 — not competitive with XGBoost's 1.303.
- The deep learning models need significantly more training data per asset (60K+ rows) to be worth re-testing. Most assets we screen don't have that depth.
- Ensemble was abandoned after the 4hr pivot because `q50_lowreg` alone was performing well enough that combining models didn't justify the complexity.
- **If we ever return to DL:** ETH (3,427 4hr bars, 60K+ 1hr bars) would be the natural retry candidate. ETH's holdout PF (1.140) for XGBoost is the lowest of the deployed assets, so DL has the most room to improve there.

---

## PC Heat & Safety (still applicable)

Running 8+ hours at high load is fine for the hardware:

- **CPU (i9-13900K):** designed for 100% sustained loads. Modern thermal management cuts power before damage.
- **GPU (RTX 4090):** throttles at 83°C, shuts down at 90°C. Gaming for 12 hrs is harder than ML training.
- **Power:** 4090 ~350W, i9 ~250W. PSU handles it.
- **Bottom line:** the box is built for this. 200-trial Optuna runs on a single asset = 2-3 hrs typical.

---

## Quick Reference: GPU vs CPU

| Model Type | Device | Reason |
|------------|--------|--------|
| XGBoost (35K rows) | CPU or GPU (both fine) | Slight overhead at this size on GPU |
| XGBoost (500K+ rows) | GPU | Enough data to amortize transfer cost |
| LSTM (PyTorch) | GPU always | 50-100x faster than CPU |
| Transformer (PyTorch) | GPU always | Attention = matrix multiply |
| Ensemble / Report | CPU | Trivial workload |
| Feature engineering | CPU | Pandas rolling, single-threaded |

---

## What to Look For in Results (winner criteria)

A winning model should have:
- **Profit factor > 1.0** (we make money after fees)
- **Walk-forward >= 4/6 ROBUST** (consistent across regimes)
- **Trade % between 1% and 25%** (selective enough to compound, frequent enough to matter)
- **High-conviction threshold worth trading** (>= 0.5% so it clears 0.04% round-trip fee comfortably)

If 200t WF degrades vs 20t WF (as happened with MKR — 4/5 → 3/5), shelve the model. That's an overfit signal.

---

## Related Docs

- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — current state, full timeline
- [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) — all 41 coins tested with the per-asset workflow
- [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) — how to push a winner to production
- [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md) — separate workstream for 1D+ horizons
