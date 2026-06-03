# Macro Model Status — Longer-Timeframe R&D (1D and beyond)

> **Doc refresh:** 2026-05-08 · **Workstream status:** R&D paused — data infrastructure complete, EDA inconclusive, no training has resumed.
> **Related docs:** [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) · [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md)

---

## Purpose

This tracks the **longer-timeframe macro model** R&D workstream. It is completely separate from the 4hr technical pipeline (tracked in [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md)).

**Why this exists:** The 4hr pipeline uses 75 technical features (RSI, MACD, Bollinger, momentum, volatility) and is deployed on 4 assets, profitable in live trading (22/22 = 100% print rate, +784% backtest on 19 trades). Every longer timeframe (8hr, 16hr, 1D, 2D, 3D, weekly) failed with the same features. The hypothesis: longer timeframes need fundamentally different inputs — macro indicators, on-chain metrics, sentiment, funding rates — that capture the forces driving multi-day moves.

**Isolation:** All code lives in `macro-features/` with its own venv, requirements.txt, and `.env`. Nothing in `btc-model/` is touched.

---

## Current State (2026-05-08)

**DATA INFRASTRUCTURE COMPLETE — EDA INCONCLUSIVE — TRAINING ON HOLD**

All free data sources tested and flowing. EDA on 1D DOT macro features did not surface a usable signal. Workstream paused while we focus on deploying FIL/SNX/CHZ/ZEC on the 4hr pipeline. Resume when (a) we have 6+ months of OKX funding/OI history accumulated, or (b) we get budget for CoinGlass / Kaiko deeper-history feeds.

---

## Data Sources

### Active (all free)

| Source | Script | Records | Date Range | Frequency | Key? |
|--------|--------|---------|-----------|-----------|------|
| FRED DXY proxy (DTWEXBGS) | `fetch_fred.py` | ~1,500 | 2020 → today | Daily | Yes (active) |
| FRED Fed Funds (DFF) | `fetch_fred.py` | ~1,500 | 2020 → today | Daily | Yes (active) |
| FRED 10Y Yields (DGS10) | `fetch_fred.py` | ~1,500 | 2020 → today | Daily | Yes (active) |
| FRED CPI (CPIAUCSL) | `fetch_fred.py` | ~75 | 2020 → today | Monthly | Yes (active) |
| yfinance S&P 500 (^GSPC) | `fetch_yfinance.py` | 1,584 | 2020 → today | Daily | No |
| yfinance VIX (^VIX) | `fetch_yfinance.py` | 1,584 | 2020 → today | Daily | No |
| yfinance Gold (GC=F) | `fetch_yfinance.py` | 1,586 | 2020 → today | Daily | No |
| yfinance DXY (DX-Y.NYB) | `fetch_yfinance.py` | 1,586 | 2020 → today | Daily | No |
| CoinGecko BTC market chart | `fetch_coingecko.py` | ~363 | Last 365 days | Daily | No |
| CoinGecko DOT market chart | `fetch_coingecko.py` | ~363 | Last 365 days | Daily | No |
| CoinGecko ETH market chart | `fetch_coingecko.py` | ~363 | Last 365 days | Daily | No |
| CoinGecko global snapshot | `fetch_coingecko.py` | 1 | Current | Snapshot | No |
| CoinGecko DeFi snapshot | `fetch_coingecko.py` | 1 | Current | Snapshot | No |
| Fear & Greed Index | `fetch_fear_greed.py` | 3,000 | 2018 → today | Daily | No |

### Dropped

| Source | Reason |
|--------|--------|
| Glassnode | API requires Professional Plan at $999/mo. Free tier has no API access. |

### Future candidates (not yet implemented)

| Source | Data | Access | Notes |
|--------|------|--------|-------|
| Blockchain.com API | BTC tx count, hash rate, active addresses | Free, no key | Good free on-chain for BTC |
| Etherscan API | ETH gas, active addresses, tx count | Free tier (5 calls/sec) | Need API key (free) |
| CryptoQuant | Exchange reserves, netflows BTC/ETH | Free tier | Limited but useful |
| **CoinGlass** | **Deep funding rate + OI history** | **$30/mo** | **Solves the OKX 3-month depth problem — top of revisit list** |

### Known limitations

- **CoinGecko:** Free API only gives trailing 365 days. A daily accumulator script is needed to build history going forward (`accumulate_coingecko_daily.py` is built; needs cron).
- **FRED:** No data on weekends/holidays — needs forward-fill when aligning with crypto (24/7).
- **yfinance DXY (DX-Y.NYB):** Volume is 0 on many rows — Yahoo data characteristic, not a bug.
- **CPI:** Monthly only — must be forward-filled to daily for feature alignment.

---

## Timeline

1. ✅ **Data infrastructure built (2026-04-22):** `macro-features/` folder, 5 fetch scripts, master test runner, all sources tested. 14 files, ~1 MB in `data/raw/`.
2. ✅ **FRED API key obtained (2026-04-22).**
3. ✅ **Glassnode dropped (2026-04-22):** $999/mo, not worth it.
4. ✅ **EDA notebook run on 1D DOT macro features:** see `macro-features/notebooks/eda_dot_macro.ipynb` and `eda_dot_macro_out.ipynb`. Inconclusive — no clean signal in 1D DOT predictions when adding the macro feature set on top of the technical baseline.
5. ✅ **Smoke test results:** `xgb_smoke_DOT_1d_macro.json` and seeded variants (`_seed42`, `_seed123`, `_unseeded`) — results varied across seeds, no robust signal.
6. **NOW (2026-05) → workstream paused.** 4hr pipeline expansion (FIL/SNX/CHZ/ZEC) takes priority. Resume when (a) 6+ months of OKX funding/OI accumulates, (b) CoinGlass budget approved, or (c) we add fundamental on-chain features.

---

## File Structure

```
macro-features/
├── README.md
├── requirements.txt
├── .env.example          (FRED_API_KEY only)
├── .env                  (gitignored, FRED key active)
├── .gitignore
├── accumulate_daily.bat  (daily CoinGecko accumulator entrypoint)
├── src/
│   ├── fetch_fred.py
│   ├── fetch_yfinance.py
│   ├── fetch_coingecko.py
│   ├── fetch_fear_greed.py
│   ├── accumulate_coingecko_daily.py
│   ├── align_macro_features.py
│   ├── build_daily_candles.py
│   ├── engineer_macro_features.py
│   ├── train_1d_macro_smoke.py
│   ├── test_all_sources.py
│   └── _io_util.py
├── data/
│   ├── raw/              (CSVs/JSONs from test run)
│   └── accumulated/      (daily CoinGecko snapshots)
├── notebooks/
│   ├── eda_dot_macro.ipynb
│   ├── eda_dot_macro_out.ipynb
│   └── explore_data.ipynb
├── results/
│   ├── xgb_smoke_DOT_1d_macro.json
│   ├── xgb_smoke_DOT_1d_macro_seed42.json
│   ├── xgb_smoke_DOT_1d_macro_seed123.json
│   └── xgb_smoke_DOT_1d_macro_unseeded.json
└── docs/
    └── 1d_feature_design.md  (feature blueprint)
```

---

## How This Relates to the 4hr Pipeline

| Aspect | 4hr Pipeline (`btc-model/`) | Macro Model (`macro-features/`) |
|--------|----------------------------|--------------------------------|
| **Status** | DEPLOYED, LIVE, PROFITABLE (4 assets) | R&D, paused after inconclusive EDA |
| **Features** | 75 technical (RSI, MACD, etc.) | Macro + on-chain + sentiment |
| **Timeframe** | 4hr predictions | 1D+ predictions (TBD) |
| **Assets** | ETH, SOL, DOT, POL (+FIL/SNX/CHZ/ZEC deploying this week) | DOT first (most data) |
| **Training data** | 4hr candles from Kraken | Macro sources + daily candles |
| **Threshold** | 0.5-1.4% per trade | Expected 2-3% per trade (if signal exists) |
| **At 10x leverage** | ~9-11% per trade | ~20-30% per trade (theoretical) |

The two pipelines may converge later (macro features added to 4hr model, or 4hr signals filtered by macro regime). For now they remain independent.

---

## Why Longer Timeframes Failed with Technical Features

All tested on DOT (best asset for data depth):

| Timeframe | 10-Trial Result | 50-Trial Result | Why It Failed |
|-----------|----------------|-----------------|---------------|
| 8hr | PF 1.33/1.33 (looked great) | PF 0.68/1.34/0.94 (collapsed) | 10-trial consistency was luck |
| 16hr | PF 0.66/1.16/no trades | not run | Mixed/weak from the start |
| 1D | PF 2.65/0.91/24.82 | 3-4 trades (stopped trading) | Optuna over-optimized to not trade |
| 2D | PF 0.30/3.01/inf | not run | 1-4 trades — insufficient sample |
| 3D | PF 0.39/236.8/inf | not run | 1-15 trades — insufficient sample |
| Weekly | PF 0.69 | not run | 111 usable rows — no signal |

**Root cause:** Technical oscillators (RSI, stochastic, MACD) capture intraday-to-multiday microstructure. At 1D+ the dominant drivers shift to macro forces: Fed decisions, regulatory news, BTC dominance rotation, on-chain whale flows, funding rate regimes. The current features can't see any of that.

---

## Why the 1D Macro Smoke Was Inconclusive

`xgb_smoke_DOT_1d_macro.json` and the seeded variants showed:
- PF varied wildly across seeds (sub-1.0 on some, > 1.5 on others)
- No clear improvement over the technical-only 1D baseline (which was also unstable: PF 2.65 / 0.91 / 24.82 across seeds)
- 178-bar holdout (the 1D test set) is too thin to distinguish signal from noise

**Hypothesis:** The macro features didn't add information because (a) FRED data is daily-aligned and barely changes day-to-day for crypto-relevant time horizons, (b) Fear & Greed and CoinGecko snapshots are aggregates of crypto sentiment which is largely already encoded in price (information leakage in a benign sense — they're not predictive, they're concurrent), (c) the dataset is too small to extract a stable signal from added noise.

**The two paths forward:**

1. **Wait for OKX funding/OI to accumulate to 6+ months** (started 2026-04, expected useful by ~2026-10). Funding rates flipping regimes is a known leading indicator for crypto multi-day moves.
2. **Subscribe to CoinGlass ($30/mo)** for deep historical funding/OI back to 2020. This would let us walk-forward validate funding/OI features properly.

---

## Resume Checklist (when we revisit)

- [ ] Verify CoinGecko daily accumulator has been running on cron (target: 6+ months of accumulated data by retry)
- [ ] Check OKX funding/OI history depth — proceed if 6+ months
- [ ] Optionally subscribe to CoinGlass for back-history
- [ ] Run `accumulate_coingecko_daily.py` audit
- [ ] Re-run EDA notebook with the new wider data window
- [ ] If correlations look promising, run a 1D smoke with the expanded feature set on multiple assets (not just DOT)
- [ ] Walk-forward test (6 windows, 50 trials/window) before any deploy decision
- [ ] If WF passes, evaluate at 1D vs 4hr trade economics — at 10× leverage with 2-3% predicted moves, target return per trade is 20-30% but signal frequency may be much lower (perhaps 1-2 per week vs 1-2 per day on 4hr)

---

## Related Docs

- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — current 4hr pipeline state
- [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) — every coin tested (4hr only)
- [`TRAINING_PLAN.md`](TRAINING_PLAN.md) — historical archive of the original BTC training plan

---

*Last updated: 2026-05-08*
