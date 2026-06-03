# 1D macro feature set — design draft

Blueprint only: no training code, no `btc-model` imports. Targets a future **daily (1D)** horizon model using **macro + market-structure** inputs separate from the live 4h technical stack.

## Data we actually have (depth)

| Source | Useful fields | Approx. depth | Caveats |
|--------|---------------|---------------|---------|
| FRED | DXY proxy (DTWEXBGS), Fed funds (DFF), 10Y (DGS10), CPI (CPIAUCSL) | Daily: ~1.6k rows since 2020 (DXY/10Y with some `.` gaps); CPI **monthly** ~75 rows | Weekends/holidays missing on many daily series; CPI low frequency |
| yfinance | SPX, VIX, gold (GC=F), ICE DXY (DX-Y.NYB) | ~1.5k+ trading days since 2020 | Yahoo quirks (e.g. zero volume on some indices) |
| Fear & Greed | Index 0–100 + label | ~3k daily since 2018 | Sentiment, not causal |
| CoinGecko raw CSV | BTC/DOT/ETH daily OHLC-style from `market_chart` | **~365 days** (public API rolling window) | Too short alone for long-history training; **accumulator** (`coingecko_daily.csv`) grows from “today” forward |

**Overlap for joint daily returns:** BTC (CoinGecko daily file) only aligns with macro indices over the **trailing ~1 year** unless BTC is sourced from elsewhere (e.g. yfinance `BTC-USD` later). EDA in the notebook highlights this as the main statistical limitation today.

---

## Proposed macro / cross-asset features (first pass)

Engineering pattern for each **level** series \(x_t\):

1. **Raw level** (optional; often non-stationary) — use sparingly or z-scored.
2. **Daily change:** \(\Delta x_t = x_t - x_{t-1}\) or **log return** for prices.
3. **N-day rolling mean / std:** e.g. N ∈ {5, 10, 20, 60} trading days.
4. **Rolling z-score:** \((x_t - \mu_{t,N}) / \sigma_{t,N}\) with min periods ~ N/2 to avoid unstable early window.

### Tier A — rates, USD, risk (FRED + yfinance)

- **USD / rates:** DXY (FRED DTWEXBGS), optional DX-Y.NYB; DFF; DGS10; CPI level and **YoY change** (from monthly CPI: `(CPI_t - CPI_{t-12m}) / CPI_{t-12m}` aligned to month-end then forward-filled to daily).
- **Risk assets:** SPX log return, VIX **level** and **daily change**, gold log return.
- **Cross:** e.g. `dgs10_minus_dff` (term-structure style spread), `spx_ret_minus_gold_ret`.

### Tier B — crypto market structure (CoinGecko + accumulator)

From **daily accumulator** (once depth exists): dominance, total cap, total volume, per-asset price / mcap / 24h change for BTC, ETH, DOT, POL.

Transforms: dominance z-score 20d/60d; `log(total_market_cap_usd)` diff; **BTC vs ETH** relative (log cap ratio or ret spread).

### Tier C — sentiment

- Fear & Greed **level**, **Δlevel**, rolling z-score 20d; optional **interaction** with VIX level (both “fear gauges”).

---

## Adapting ideas from the 4h `features.py` pipeline (no code sharing)

The production file builds **75** columns on OHLCV + `ta` indicators with `bar_hours` scaling (`_p(w, bar_hours)` maps 1h-style period counts to 4h bar counts). For **1D bars**, the same *ideas* transfer with **`bar_hours=24`** (or native daily bars so `_p` collapses windows):

| Family (4h pipeline) | 1D adaptation |
|----------------------|-------------|
| SMA / EMA (7,14,24,48,168 **hours** in names) | Map to **days**: e.g. 7h → 1d, 24h → 1d, 168h → 7d → use windows **[3, 5, 10, 20, 60]** daily bars as a cleaner 1D convention (rename in a new module; do not reuse 75 names blindly). |
| RSI(14), RSI(24) | RSI on **daily** close with windows 14 and 24 **days** (or 10/20 if sample size limited). |
| MACD, Bollinger, ATR, Stochastic | Standard daily OHLC from synthetic daily candles (BTC/ETH/DOT). |
| Multi-horizon returns `return_{lag}h` | Replace with **1d, 2d, 3d, 5d, 10d, 20d** log returns. |
| Volatility regime (`vol_24h`, `vol_168h`, ratios, percentiles) | Use **5d / 20d / 60d** realized vol on daily returns; vol ratio 20/60. |
| Volume features | Use **CoinGecko 24h volume** or exchange volume if added later; rolling z-scores. |
| Time features (hour, DOW) | Replace with **day-of-month**, **month**, **quarter** sin/cos encodings (macro seasonality). |

**Estimated adapted “technical-on-daily” count:** roughly **40–55** features if we mirror the main groups without every micro-variant (streak features can be shortened).

---

## Combined feature count (order of magnitude)

| Block | Count (rough) |
|-------|----------------|
| Macro / rates / FX / risk (Tier A + transforms) | 35–55 |
| Crypto structure + accumulator (Tier B) | 15–25 |
| Sentiment (Tier C) | 6–12 |
| Daily technicals on BTC (and optionally ETH/DOT) from OHLC | 40–55 |
| **Total** | **~100–150** before correlation pruning |

Start with **~60–80** for a first smoke: Tier A + FG + BTC daily tech + a handful of dominance / cap features from the accumulator once ≥6 months of rows exist.

---

## Training rows after engineering (expectations)

- **Calendar:** ~1,500 business days since 2020 for equities/rates on aligned panels.
- **Effective rows after warm-up:** first **max(N)** days lost to rolling windows (e.g. 60d z-score). Expect **~1,400–1,450** usable daily rows for macro-only models aligned to SPX calendar.
- **BTC-targeted models using only free CoinGecko history CSV:** **~300** overlapping rows until another BTC source is added or the accumulator matures.
- **CPI:** monthly → after upsampling to daily with ffill, still only **~75** independent CPI readings; treat CPI features as slow state variables, not high-frequency signal.

---

## Risks and gaps

1. **CoinGecko public history cap** — rolling 365d; mitigated by `accumulate_coingecko_daily.py` + optional paid tier or yfinance BTC later.
2. **FRED / market calendars** — misalignment around holidays; use explicit calendar merge + ffill with documented max gap.
3. **Look-ahead** — CPI releases are **revised**; FRED `realtime_*` fields exist; for v1 assume **vintage-as-published** risk is acceptable.
4. **Stable correlations ≠ edges** — EDA heatmaps are descriptive; walk-forward validation still required.
5. **POL / MATIC id drift** — CoinGecko `matic-network` may return empty; accumulator falls back to `polygon-ecosystem-token`; verify periodically.

---

## Next implementation steps (not in this doc)

1. Add optional **yfinance BTC-USD** daily for long BTC history aligned to macro.
2. Build `src/build_daily_panel.py` that outputs a single **Parquet** / CSV panel and frozen feature list.
3. Define **1D target** (e.g. next-day BTC log return, or next-week if horizon shifts) and leakage checks.
4. First **walk-forward** smoke with regularized linear / small GBM before heavy Optuna.
