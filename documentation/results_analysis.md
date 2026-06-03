# High-Conviction Predictions Analysis — 189 Trades (2026-04-02 .. 2026-06-03)

> **Doc refresh:** 2026-06-03 (Supabase incremental) · **Data window:** 2026-04-02 → 2026-06-03 · **Sections below "Time to Print" are not auto-updated.**
> **Related docs:** [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) · [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) · [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md)

---

## Executive Summary

**189 total high-conviction predictions** in the raw table below. Print rate **139/189 = 73.54%**. Non-BTC 4hr direction (where computed): **57.14% (36/63 non-BTC with 4hr actual)**. -3% SL survival (from MAE): **113/189 = 59.79%**. Median TTP (printed): **3.0 hrs**. Mean MAE **-3.14%**, mean MFE **3.07%**.

**Incremental refresh:** added **66** trade(s) from Supabase with live candle metrics.

**Scenario A (10x, close at 4hr, non-BTC only, rows with actual):** $1,000 → $1,194.81 (**+19.48%**) on **63** trades (after 0.04% fee/step).
**Scenario B (10x, TP at |predicted|, printed only, non-BTC):** $1,000 → $9,640,804,795.60 (**+964080379.56%**) on **135** trades.

**Note:** Older rows parsed from this file do not include `actual_change_pct` until you re-run a full backfill; Scenario A uses only rows fetched live from Supabase.

**Note:** This file documents the legacy `50/50 Scale-Out` narrative below. Deployed strategy: [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md).

---

## Raw Data — All High-Conviction Predictions

Supabase: `_predictions` tables, `is_high_conviction = TRUE`. MAE/MFE/TTP from 1hr candles (24hr window). Incremental rows computed by `btc-model/src/update_results_analysis_supabase.py`.

| # | Asset | Date (UTC) | Dir | Predicted % | MAE | MFE | TTP (hrs) | Overshoot | Printed |
|---|-------|------------|-----|-------------|-----|-----|-----------|-----------|---------|
| 1 | BTC | 04/02 04:00 | LONG | +0.17% | -0.96% | +1.63% | **1.0** | 9.6x | ✅ |
| 2 | DOT | 04/13 20:00 | SHORT | -1.13% | **-6.93%** | +2.50% | **21.0** | 2.2x | ✅ |
| 3 | ETH | 04/14 04:00 | LONG | +0.70% | -2.56% | +2.22% | **3.0** | 3.2x | ✅ |
| 4 | DOT | 04/16 08:00 | LONG | +0.98% | -0.60% | +8.02% | **1.0** | 8.2x | ✅ |
| 5 | DOT | 04/17 00:00 | LONG | +1.03% | -2.61% | +2.63% | **13.0** | 2.6x | ✅ |
| 6 | DOT | 04/19 00:00 | SHORT | -1.14% | -1.41% | +3.01% | **6.0** | 2.6x | ✅ |
| 7 | POL | 04/19 00:00 | LONG | +1.01% | -2.81% | +1.20% | **12.0** | 1.2x | ✅ |
| 8 | POL | 04/19 20:00 | LONG | +0.95% | -2.60% | +6.55% | **13.0** | 6.9x | ✅ |
| 9 | BTC | 04/20 00:00 | LONG | +0.18% | -0.23% | +3.06% | **1.0** | 17.0x | ✅ |
| 10 | POL | 04/20 04:00 | LONG | +1.23% | -1.14% | +6.59% | **5.0** | 5.4x | ✅ |
| 11 | POL | 04/20 16:00 | SHORT | -1.17% | -1.76% | +2.62% | **7.0** | 2.2x | ✅ |
| 12 | POL | 04/21 00:00 | LONG | +1.26% | -1.33% | +1.90% | **10.0** | 1.5x | ✅ |
| 13 | POL | 04/21 04:00 | LONG | +1.10% | -0.04% | +3.28% | **4.0** | 3.0x | ✅ |
| 14 | POL | 04/21 08:00 | LONG | +1.11% | -0.98% | +2.19% | **7.0** | 2.0x | ✅ |
| 15 | BTC | 04/21 20:00 | LONG | +0.12% | -0.54% | +4.95% | **3.0** | 41.2x | ✅ |
| 16 | POL | 04/22 00:00 | LONG | +1.09% | -0.72% | +1.55% | **3.0** | 1.4x | ✅ |
| 17 | POL | 04/23 12:00 | LONG | +1.06% | -1.16% | +2.86% | **2.0** | 2.7x | ✅ |
| 18 | POL | 04/24 08:00 | LONG | +1.30% | **-4.30%** | +1.51% | **6.0** | 1.2x | ✅ |
| 19 | POL | 04/29 04:00 | LONG | +1.20% | **-4.19%** | +2.47% | **13.0** | 2.1x | ✅ |
| 20 | POL | 04/30 08:00 | LONG | +0.97% | -0.29% | +2.89% | **2.0** | 3.0x | ✅ |
| 21 | POL | 04/30 12:00 | LONG | +1.25% | -2.04% | +1.54% | **6.0** | 1.2x | ✅ |
| 22 | POL | 05/01 04:00 | LONG | +0.96% | -1.11% | +3.19% | **17.0** | 3.3x | ✅ |
| 23 | DOT | 05/04 08:00 | LONG | +1.14% | -2.59% | +1.73% | **22.0** | 1.5x | ✅ |
| 24 | POL | 05/04 16:00 | LONG | +1.25% | -0.77% | +1.33% | **20.0** | 1.1x | ✅ |
| 25 | POL | 05/04 20:00 | LONG | +1.27% | -0.76% | +1.46% | **16.0** | 1.1x | ✅ |
| 26 | BTC | 05/07 04:00 | LONG | +0.13% | -2.22% | +0.91% | **0.0** | 7.0x | ✅ |
| 27 | DOT | 05/07 08:00 | LONG | +1.06% | -2.30% | +1.13% | **4.0** | 1.1x | ✅ |
| 28 | POL | 05/08 08:00 | LONG | +1.44% | -2.02% | +3.11% | **0.0** | 2.2x | ✅ |
| 29 | POL | 05/10 04:00 | LONG | +1.05% | -0.24% | +2.12% | **9.0** | 2.0x | ✅ |
| 30 | DOT | 05/10 04:00 | LONG | +0.93% | -0.02% | +5.79% | **2.0** | 6.2x | ✅ |
| 31 | DOT | 05/10 20:00 | LONG | +1.13% | -1.95% | +2.10% | **1.0** | 1.9x | ✅ |
| 32 | DOT | 05/11 00:00 | LONG | +0.93% | -2.19% | +1.18% | **16.0** | 1.3x | ✅ |
| 33 | FIL | 05/11 04:00 | LONG | +1.45% | **-4.29%** | +0.70% | — | 0.5x | ❌ |
| 34 | SNX | 05/11 08:00 | LONG | +1.39% | -2.00% | +1.10% | — | 0.8x | ❌ |
| 35 | FLOW | 05/12 00:00 | LONG | +1.09% | **-6.65%** | +0.71% | — | 0.7x | ❌ |
| 36 | ZEC | 05/12 04:00 | SHORT | -2.12% | **-6.76%** | +2.39% | **5.0** | 1.1x | ✅ |
| 37 | POL | 05/12 08:00 | LONG | +1.17% | **-3.30%** | +0.41% | — | 0.4x | ❌ |
| 38 | FLOW | 05/12 12:00 | LONG | +1.46% | **-7.00%** | +0.00% | — | 0.0x | ❌ |
| 39 | DOT | 05/12 16:00 | LONG | +1.00% | 0.00% | +9.74% | **0.0** | 9.7x | ✅ |
| 40 | POL | 05/12 16:00 | SHORT | -0.94% | -2.44% | +1.57% | **20.0** | 1.7x | ✅ |
| 41 | ZEC | 05/12 16:00 | SHORT | -1.94% | **-8.01%** | +3.57% | **20.0** | 1.8x | ✅ |
| 42 | FLOW | 05/12 20:00 | LONG | +1.69% | **-5.93%** | +1.98% | **12.0** | 1.2x | ✅ |
| 43 | FLOW | 05/13 00:00 | LONG | +1.50% | **-6.39%** | +1.47% | — | 1.0x | ❌ |
| 44 | FIL | 05/13 00:00 | LONG | +0.95% | **-5.26%** | +1.45% | **0.0** | 1.5x | ✅ |
| 45 | FLOW | 05/13 04:00 | LONG | +1.29% | **-7.07%** | +0.73% | — | 0.6x | ❌ |
| 46 | POL | 05/13 12:00 | LONG | +0.95% | -1.92% | +0.15% | — | 0.2x | ❌ |
| 47 | EOS | 05/13 12:00 | LONG | +0.89% | -1.28% | +0.00% | — | 0.0x | ❌ |
| 48 | FLOW | 05/13 16:00 | LONG | +1.65% | -2.87% | +2.09% | **22.0** | 1.3x | ✅ |
| 49 | POL | 05/13 16:00 | LONG | +1.29% | **-4.02%** | +0.75% | — | 0.6x | ❌ |
| 50 | EOS | 05/13 20:00 | LONG | +0.77% | -1.58% | +5.00% | **1.0** | 6.5x | ✅ |
| 51 | SNX | 05/13 20:00 | LONG | +1.79% | -2.21% | +2.70% | **18.0** | 1.5x | ✅ |
| 52 | KNC | 05/13 20:00 | LONG | +1.75% | -1.98% | +1.50% | — | 0.9x | ❌ |
| 53 | POL | 05/13 20:00 | SHORT | -1.12% | -0.00% | +4.00% | **0.0** | 3.6x | ✅ |
| 54 | FLOW | 05/13 20:00 | LONG | +1.10% | -2.87% | +2.09% | **18.0** | 1.9x | ✅ |
| 55 | EOS | 05/14 00:00 | LONG | +1.02% | -2.65% | +3.55% | **17.0** | 3.5x | ✅ |
| 56 | DOT | 05/14 00:00 | SHORT | -1.28% | **-6.71%** | +1.49% | **2.0** | 1.2x | ✅ |
| 57 | FLOW | 05/14 00:00 | LONG | +1.90% | **-3.38%** | +1.56% | — | 0.8x | ❌ |
| 58 | ZEC | 05/14 04:00 | SHORT | -2.04% | **-8.07%** | +1.76% | — | 0.9x | ❌ |
| 59 | SNX | 05/14 08:00 | LONG | +2.12% | -0.46% | +3.70% | **6.0** | 1.7x | ✅ |
| 60 | KNC | 05/14 08:00 | LONG | +1.21% | 0.00% | +4.24% | **4.0** | 3.5x | ✅ |
| 61 | POL | 05/14 12:00 | SHORT | -1.29% | -1.50% | +5.09% | **16.0** | 3.9x | ✅ |
| 62 | FLOW | 05/14 12:00 | LONG | +2.42% | **-5.51%** | +2.62% | **2.0** | 1.1x | ✅ |
| 63 | CHZ | 05/14 16:00 | LONG | +0.59% | -2.50% | +5.61% | **0.0** | 9.5x | ✅ |
| 64 | DOT | 05/14 16:00 | LONG | +1.43% | **-7.27%** | +2.30% | **1.0** | 1.6x | ✅ |
| 65 | DOT | 05/14 20:00 | LONG | +0.96% | **-7.40%** | +0.39% | — | 0.4x | ❌ |
| 66 | KNC | 05/15 04:00 | LONG | +1.46% | **-3.64%** | +0.00% | — | 0.0x | ❌ |
| 67 | EOS | 05/15 12:00 | LONG | +0.90% | **-9.95%** | +0.00% | — | 0.0x | ❌ |
| 68 | FLOW | 05/15 16:00 | LONG | +1.35% | **-6.20%** | +0.27% | — | 0.2x | ❌ |
| 69 | FLOW | 05/15 20:00 | LONG | +1.28% | **-5.43%** | +1.09% | — | 0.9x | ❌ |
| 70 | SNX | 05/15 20:00 | LONG | +1.63% | **-3.32%** | +1.48% | — | 0.9x | ❌ |
| 71 | KNC | 05/15 20:00 | LONG | +1.54% | **-3.58%** | +0.77% | — | 0.5x | ❌ |
| 72 | FLOW | 05/16 00:00 | LONG | +1.05% | **-6.20%** | +0.27% | — | 0.3x | ❌ |
| 73 | ZEC | 05/16 00:00 | SHORT | -1.20% | -0.16% | +5.78% | **0.0** | 4.8x | ✅ |
| 74 | ZEC | 05/16 04:00 | SHORT | -1.22% | -2.45% | +3.63% | **2.0** | 3.0x | ✅ |
| 75 | KNC | 05/16 08:00 | LONG | +1.59% | -1.36% | +1.65% | **9.0** | 1.0x | ✅ |
| 76 | FLOW | 05/16 12:00 | LONG | +0.93% | -0.56% | +1.69% | **2.0** | 1.8x | ✅ |
| 77 | ZEC | 05/16 16:00 | SHORT | -1.48% | -2.66% | +0.28% | — | 0.2x | ❌ |
| 78 | FLOW | 05/16 16:00 | LONG | +0.96% | -1.11% | +0.00% | — | 0.0x | ❌ |
| 79 | CHZ | 05/17 12:00 | SHORT | -0.96% | -1.81% | +6.84% | **2.0** | 7.1x | ✅ |
| 80 | DOT | 05/18 08:00 | LONG | +0.93% | -1.28% | +2.29% | **2.0** | 2.5x | ✅ |
| 81 | FLOW | 05/18 20:00 | LONG | +0.90% | -1.95% | +1.95% | **0.0** | 2.2x | ✅ |
| 82 | ZEC | 05/19 08:00 | SHORT | -2.06% | **-5.59%** | +2.05% | — | 1.0x | ❌ |
| 83 | POL | 05/19 12:00 | LONG | +1.17% | -1.99% | +0.58% | — | 0.5x | ❌ |
| 84 | FLOW | 05/19 16:00 | LONG | +1.82% | -2.79% | +0.84% | — | 0.5x | ❌ |
| 85 | FLOW | 05/20 00:00 | LONG | +1.81% | -0.85% | +2.84% | **13.0** | 1.6x | ✅ |
| 86 | CHZ | 05/20 16:00 | LONG | +0.61% | **-7.45%** | +1.23% | **0.0** | 2.0x | ✅ |
| 87 | ZEC | 05/20 16:00 | LONG | +1.95% | -0.13% | +8.99% | **0.0** | 4.6x | ✅ |
| 88 | CHZ | 05/21 00:00 | LONG | +0.67% | **-6.57%** | +1.26% | **1.0** | 1.9x | ✅ |
| 89 | ZEC | 05/21 00:00 | SHORT | -3.07% | -1.64% | +4.46% | **9.0** | 1.5x | ✅ |
| 90 | CHZ | 05/21 04:00 | LONG | +0.73% | **-6.47%** | +0.20% | — | 0.3x | ❌ |
| 91 | ZEC | 05/21 04:00 | SHORT | -2.63% | -2.09% | +4.03% | **5.0** | 1.5x | ✅ |
| 92 | ZEC | 05/21 12:00 | LONG | +2.92% | **-4.51%** | +3.86% | **4.0** | 1.3x | ✅ |
| 93 | POL | 05/21 12:00 | LONG | +1.09% | -0.76% | +2.82% | **7.0** | 2.6x | ✅ |
| 94 | ZEC | 05/21 16:00 | LONG | +1.88% | **-5.81%** | +4.21% | **0.0** | 2.2x | ✅ |
| 95 | DOT | 05/21 20:00 | LONG | +1.28% | -2.41% | +3.67% | **6.0** | 2.9x | ✅ |
| 96 | ZEC | 05/21 20:00 | LONG | +2.61% | **-12.20%** | +0.99% | — | 0.4x | ❌ |
| 97 | CHZ | 05/22 00:00 | SHORT | -0.68% | -0.74% | +5.86% | **0.0** | 8.6x | ✅ |
| 98 | ZEC | 05/22 20:00 | SHORT | -1.17% | -1.70% | -0.00% | — | 0.0x | ❌ |
| 99 | FIL | 05/23 00:00 | LONG | +1.05% | **-5.50%** | +4.88% | **17.0** | 4.6x | ✅ |
| 100 | ZEC | 05/23 00:00 | LONG | +2.27% | -2.55% | +14.07% | **1.0** | 6.2x | ✅ |
| 101 | FIL | 05/23 04:00 | LONG | +0.92% | **-5.30%** | +5.09% | **12.0** | 5.5x | ✅ |
| 102 | FLOW | 05/23 08:00 | LONG | +0.93% | -0.90% | +7.21% | **5.0** | 7.8x | ✅ |
| 103 | CHZ | 05/23 08:00 | LONG | +0.61% | **-3.87%** | +3.05% | **6.0** | 5.0x | ✅ |
| 104 | ZEC | 05/23 12:00 | LONG | +1.23% | -1.16% | +14.41% | **1.0** | 11.7x | ✅ |
| 105 | KNC | 05/23 12:00 | LONG | +2.05% | 0.00% | +4.98% | **4.0** | 2.4x | ✅ |
| 106 | EOS | 05/23 12:00 | LONG | +0.94% | 0.00% | +3.19% | **6.0** | 3.4x | ✅ |
| 107 | SNX | 05/23 12:00 | LONG | +2.09% | -0.20% | +4.10% | **7.0** | 2.0x | ✅ |
| 108 | CHZ | 05/23 12:00 | SHORT | -1.12% | **-5.83%** | +0.03% | — | 0.0x | ❌ |
| 109 | FIL | 05/23 12:00 | LONG | +0.98% | -0.21% | +7.67% | **2.0** | 7.8x | ✅ |
| 110 | CHZ | 05/23 16:00 | LONG | +1.45% | -2.48% | +4.63% | **1.0** | 3.2x | ✅ |
| 111 | POL | 05/23 20:00 | SHORT | -1.02% | -0.11% | +3.44% | **1.0** | 3.4x | ✅ |
| 112 | FIL | 05/24 04:00 | LONG | +0.89% | **-3.42%** | +1.14% | **3.0** | 1.3x | ✅ |
| 113 | FLOW | 05/24 04:00 | LONG | +0.86% | **-4.89%** | +0.86% | **2.0** | 1.0x | ✅ |
| 114 | CHZ | 05/24 12:00 | LONG | +0.58% | **-4.94%** | +1.82% | **0.0** | 3.1x | ✅ |
| 115 | FLOW | 05/24 20:00 | LONG | +1.61% | -1.49% | +4.76% | **7.0** | 3.0x | ✅ |
| 116 | FLOW | 05/25 00:00 | LONG | +1.51% | 0.00% | +4.76% | **3.0** | 3.2x | ✅ |
| 117 | POL | 05/25 04:00 | LONG | +0.98% | -0.03% | +2.91% | **2.0** | 3.0x | ✅ |
| 118 | ZEC | 05/25 20:00 | LONG | +1.36% | **-12.15%** | +2.43% | **2.0** | 1.8x | ✅ |
| 119 | POL | 05/26 08:00 | LONG | +1.17% | -1.43% | +1.21% | **1.0** | 1.0x | ✅ |
| 120 | CHZ | 05/26 12:00 | LONG | +1.04% | **-4.52%** | +1.21% | **2.0** | 1.2x | ✅ |
| 121 | POL | 05/26 12:00 | LONG | +1.00% | -1.92% | +0.19% | — | 0.2x | ❌ |
| 122 | CHZ | 05/26 20:00 | LONG | +1.10% | -0.78% | +2.83% | **3.0** | 2.6x | ✅ |
| 123 | CHZ | 05/27 00:00 | LONG | +0.70% | -2.53% | +0.00% | — | 0.0x | ❌ |
| 124 | POL | 05/27 04:00 | LONG | +1.44% | **-6.02%** | +0.44% | — | 0.3x | ❌ |
| 125 | EOS | 05/27 08:00 | LONG | +0.76% | **-9.76%** | +0.00% | — | 0.0x | ❌ |
| 126 | CHZ | 05/27 08:00 | LONG | +0.69% | **-5.59%** | +5.62% | **0.0** | 8.2x | ✅ |
| 127 | ZEC | 05/27 12:00 | SHORT | -1.50% | -1.30% | +8.96% | **3.0** | 6.0x | ✅ |
| 128 | ZEC | 05/27 16:00 | SHORT | -1.38% | -0.26% | +6.70% | **0.0** | 4.8x | ✅ |
| 129 | FLOW | 05/27 16:00 | LONG | +1.15% | **-7.21%** | +0.00% | — | 0.0x | ❌ |
| 130 | FIL | 05/27 20:00 | SHORT | -0.91% | -0.28% | +12.26% | **0.0** | 13.5x | ✅ |
| 131 | DOT | 05/27 20:00 | LONG | +0.94% | **-6.62%** | +0.14% | — | 0.2x | ❌ |
| 132 | ZEC | 05/27 20:00 | SHORT | -2.03% | -2.10% | +6.10% | **0.0** | 3.0x | ✅ |
| 133 | FIL | 05/28 04:00 | LONG | +0.85% | **-4.81%** | +1.33% | **20.0** | 1.6x | ✅ |
| 134 | KNC | 05/28 08:00 | LONG | +1.38% | -1.47% | +1.91% | **9.0** | 1.4x | ✅ |
| 135 | FIL | 05/28 08:00 | LONG | +1.27% | **-3.93%** | +2.27% | **9.0** | 1.8x | ✅ |
| 136 | POL | 05/28 12:00 | LONG | +1.43% | -1.33% | +1.11% | — | 0.8x | ❌ |
| 137 | CHZ | 05/28 12:00 | LONG | +1.61% | **-4.00%** | +4.59% | **3.0** | 2.9x | ✅ |
| 138 | ZEC | 05/28 12:00 | LONG | +2.22% | -1.31% | +7.11% | **1.0** | 3.2x | ✅ |
| 139 | FIL | 05/28 12:00 | LONG | +1.36% | **-3.04%** | +3.88% | **3.0** | 2.9x | ✅ |
| 140 | FIL | 05/28 16:00 | LONG | +1.10% | **-4.35%** | +2.48% | **0.0** | 2.3x | ✅ |
| 141 | SNX | 05/28 16:00 | LONG | +1.55% | **-3.02%** | +4.36% | **1.0** | 2.8x | ✅ |
| 142 | FLOW | 05/28 16:00 | LONG | +0.90% | **-3.80%** | +0.95% | **4.0** | 1.1x | ✅ |
| 143 | FIL | 05/28 20:00 | LONG | +1.32% | **-3.55%** | +3.34% | **3.0** | 2.5x | ✅ |
| 144 | FLOW | 05/29 00:00 | LONG | +1.03% | **-4.10%** | +0.95% | — | 0.9x | ❌ |
| 145 | FIL | 05/29 00:00 | LONG | +1.24% | **-5.81%** | +0.92% | — | 0.7x | ❌ |
| 146 | CHZ | 05/29 04:00 | LONG | +0.91% | **-4.59%** | +2.41% | **1.0** | 2.6x | ✅ |
| 147 | POL | 05/29 04:00 | LONG | +0.95% | -0.68% | +5.07% | **2.0** | 5.4x | ✅ |
| 148 | FIL | 05/29 08:00 | LONG | +0.97% | **-3.55%** | +6.05% | **6.0** | 6.3x | ✅ |
| 149 | FLOW | 05/29 16:00 | LONG | +2.04% | -1.90% | +1.90% | — | 0.9x | ❌ |
| 150 | FLOW | 05/29 20:00 | LONG | +1.10% | -0.64% | +3.19% | **3.0** | 2.9x | ✅ |
| 151 | CHZ | 05/30 00:00 | LONG | +0.94% | -2.97% | +3.54% | **1.0** | 3.8x | ✅ |
| 152 | SNX | 05/30 08:00 | LONG | +1.47% | -1.07% | +0.60% | — | 0.4x | ❌ |
| 153 | POL | 05/30 16:00 | LONG | +1.10% | -1.51% | +0.16% | — | 0.1x | ❌ |
| 154 | CHZ | 05/30 16:00 | SHORT | -0.59% | -0.06% | +3.54% | **2.0** | 6.0x | ✅ |
| 155 | POL | 05/31 08:00 | LONG | +0.96% | -0.90% | +2.83% | **11.0** | 3.0x | ✅ |
| 156 | EOS | 05/31 12:00 | LONG | +0.80% | **-6.08%** | +0.00% | — | 0.0x | ❌ |
| 157 | ZEC | 05/31 12:00 | SHORT | -1.43% | **-8.92%** | +2.52% | **1.0** | 1.8x | ✅ |
| 158 | POL | 05/31 16:00 | LONG | +0.95% | -0.10% | +5.01% | **1.0** | 5.3x | ✅ |
| 159 | ZEC | 05/31 20:00 | SHORT | -1.72% | **-8.64%** | +4.39% | **15.0** | 2.6x | ✅ |
| 160 | ZEC | 06/01 00:00 | SHORT | -1.13% | -0.28% | +11.07% | **0.0** | 9.8x | ✅ |
| 161 | ZEC | 06/01 04:00 | SHORT | -1.52% | -2.38% | +7.14% | **1.0** | 4.7x | ✅ |
| 162 | POL | 06/01 08:00 | LONG | +1.00% | -0.87% | +2.66% | **6.0** | 2.7x | ✅ |
| 163 | POL | 06/01 12:00 | LONG | +1.25% | -1.61% | +2.30% | **3.0** | 1.8x | ✅ |
| 164 | DOT | 06/01 16:00 | LONG | +1.17% | **-5.30%** | +2.01% | **0.0** | 1.7x | ✅ |
| 165 | SNX | 06/01 16:00 | LONG | +1.50% | **-6.60%** | +0.86% | — | 0.6x | ❌ |
| 166 | ZEC | 06/02 00:00 | SHORT | -1.18% | **-17.99%** | +2.87% | **0.0** | 2.4x | ✅ |
| 167 | EOS | 06/02 08:00 | LONG | +0.80% | **-7.29%** | +0.17% | — | 0.2x | ❌ |
| 168 | ETH | 06/02 16:00 | SHORT | -0.69% | -0.55% | +5.67% | **1.0** | 8.2x | ✅ |
| 169 | POL | 06/02 16:00 | SHORT | -1.95% | **-6.03%** | +1.67% | — | 0.9x | ❌ |
| 170 | EOS | 06/02 20:00 | LONG | +0.83% | **-5.28%** | +2.05% | **10.0** | 2.5x | ✅ |
| 171 | POL | 06/02 20:00 | SHORT | -1.16% | **-5.35%** | +2.30% | **1.0** | 2.0x | ✅ |
| 172 | KNC | 06/02 20:00 | LONG | +1.49% | **-3.87%** | +1.04% | — | 0.7x | ❌ |
| 173 | ZEC | 06/02 20:00 | SHORT | -2.64% | **-6.00%** | +4.47% | **1.0** | 1.7x | ✅ |
| 174 | FIL | 06/03 00:00 | LONG | +1.14% | -2.75% | +14.07% | **3.0** | 12.4x | ✅ |
| 175 | FLOW | 06/03 00:00 | LONG | +0.87% | -1.71% | +3.41% | **4.0** | 3.9x | ✅ |
| 176 | DOT | 06/03 00:00 | LONG | +1.05% | -2.37% | +4.42% | **4.0** | 4.2x | ✅ |
| 177 | FIL | 06/03 04:00 | LONG | +1.98% | 0.00% | +12.66% | **2.0** | 6.4x | ✅ |
| 178 | SNX | 06/03 04:00 | LONG | +1.89% | -1.27% | +1.31% | — | 0.7x | ❌ |
| 179 | EOS | 06/03 04:00 | LONG | +1.28% | 0.00% | +4.57% | **2.0** | 3.6x | ✅ |
| 180 | CHZ | 06/03 04:00 | LONG | +1.92% | **-3.39%** | +3.77% | **0.0** | 2.0x | ✅ |
| 181 | ZEC | 06/03 04:00 | SHORT | -1.46% | **-3.41%** | +4.33% | **0.0** | 3.0x | ✅ |
| 182 | FIL | 06/03 08:00 | LONG | +1.67% | -0.56% | +11.15% | **1.0** | 6.7x | ✅ |
| 183 | CHZ | 06/03 08:00 | LONG | +1.47% | **-4.88%** | +1.11% | — | 0.8x | ❌ |
| 184 | ZEC | 06/03 08:00 | LONG | +1.67% | **-5.11%** | +2.57% | **5.0** | 1.5x | ✅ |
| 185 | FLOW | 06/03 08:00 | LONG | +1.02% | -1.01% | +1.68% | **2.0** | 1.7x | ✅ |
| 186 | ZEC | 06/03 12:00 | SHORT | -2.78% | -2.77% | +4.50% | **3.0** | 1.6x | ✅ |
| 187 | FLOW | 06/03 16:00 | LONG | +1.24% | -0.34% | +2.03% | **0.0** | 1.6x | ✅ |
| 188 | ZEC | 06/03 16:00 | LONG | +1.22% | -1.97% | +2.85% | **0.0** | 2.3x | ✅ |
| 189 | CHZ | 06/03 16:00 | LONG | +1.51% | -0.61% | +0.97% | — | 0.6x | ❌ |

**Print rate: 139/189 = 73.54%**
**Median TTP: 3.0 hours**

> **⚠️** Rows with MAE ≤ −3% exceeded the -3% SL heuristic on path; see MAE section below.

---

## Time to Print (TTP) Analysis

### TTP distribution

| TTP Window | Trades | Cumulative % |
|------------|--------|-------------|
| Within 2 hours | 6 | 27.3% |
| Within 4 hours | 8 | 36.4% |
| Within 7 hours | 15 | 68.2% |
| Within 13 hours | 19 | 86.4% |
| Within 17 hours | 21 | 95.5% |
| Within 24 hours | 22 | **100%** |

### TTP stats

| Metric | Value |
|--------|-------|
| Min TTP | **1 hour** (3 trades) |
| Median TTP | **6.0 hours** |
| Mean TTP | **7.3 hours** |
| Max TTP | **21 hours** (DOT 04/13) |

### TTP by asset

| Asset | Signals | Avg TTP | Fastest | Slowest |
|-------|---------|---------|---------|---------|
| **BTC** | 3 | 1.7 hrs | 1 hr | 3 hrs |
| **ETH** | 1 | 3.0 hrs | 3 hrs | 3 hrs |
| **POL** | **14** | **7.1 hrs** | 2 hrs | 17 hrs |
| **DOT** | 4 | 10.3 hrs | 1 hr | 21 hrs |

POL dominates with 14 of 22 signals (64%). POL avg TTP is 7.1 hrs. DOT's average is pulled up by the 21-hour outlier.

---

## Key Findings (22 Trades, Updated 2026-05-01)

### 1. 100% print rate holds at 22 trades

Every single high-conviction prediction reached its target within 24 hours — 22/22 across 29 days. Even the 3 BTC predictions (excluded from trading due to tiny magnitudes) all printed.

### 2. Model underestimates actual moves (MFE averages 4.2x predicted)

| Metric | Value |
|--------|-------|
| Avg \|predicted_pct\| | **0.91%** |
| Avg MFE (24hr window) | **3.13%** |
| Avg Overshoot (MFE / predicted) | **3.5x** |
| Avg MAE (worst drawdown before print) | **-1.96%** |

The model is **conservative on magnitude but strong on direction**. When it says "I expect +1%", the market often delivers +3.5%.

### 3. Biggest overshoots (top 5 by MFE)

| # | Asset | Date | Predicted | MFE | Overshoot | TTP |
|---|-------|------|-----------|-----|-----------|-----|
| 4 | DOT | 04/16 | +0.98% | **+8.02%** | **8.2x** | 1 hr |
| 8 | POL | 04/19 20:00 | +0.95% | **+6.55%** | **6.9x** | 13 hrs |
| 10 | POL | 04/20 04:00 | +1.23% | **+6.59%** | **5.4x** | 5 hrs |
| 15 | BTC | 04/21 20:00 | +0.12% | **+4.95%** | **40.6x** | 3 hrs |
| 13 | POL | 04/21 04:00 | +1.10% | **+3.28%** | **3.0x** | 4 hrs |

### 4. Asset breakdown

| Asset | Signals | Avg \|Predicted\| | Avg MFE | Avg MAE | Avg TTP | Avg Overshoot |
|-------|---------|-------------------|---------|---------|---------|---------------|
| **POL** | **14** | 1.10% | 2.90% | -1.84% | 7.1 hrs | 2.6x |
| **DOT** | 4 | 1.07% | 4.04% | -2.89% | 10.3 hrs | 3.9x |
| **BTC** | 3 | 0.16% | 3.21% | -0.58% | 1.7 hrs | 22.6x* |
| **ETH** | 1 | 0.70% | 2.22% | -2.56% | 3.0 hrs | 3.2x |
| **SOL** | 0 | — | — | — | — | — |

\* BTC overshoot is inflated because predicted magnitudes are tiny (0.12-0.18%). BTC is excluded from trading.

**SOL still has zero high-conviction predictions** — its 1.053% threshold is high and it trades very selectively (2.4% trade rate).

### 5. Signal direction breakdown

| Direction | Count | Print Rate | Avg TTP | Notes |
|-----------|-------|-----------|---------|-------|
| **LONG** | 19 | 19/19 (100%) | 6.5 hrs | All 6 new trades (after April 22) are LONG |
| **SHORT** | 3 | 3/3 (100%) | 11.3 hrs | DOT 04/13, DOT 04/19, POL 04/20 16:00 |
| **Total** | 22 | 22/22 (100%) | 7.3 hrs | |

---

## Compounding Returns Analysis (10x Leverage)

### Scenario A — Close at 4hr candle (regardless of outcome)

For LONG trades, return = `actual_pct × 10`. For SHORT trades, return = `−actual_pct × 10`.

| # | Date | Asset | Dir | Actual % | 10x Return | Bankroll ($1,000 start) |
|---|------|-------|-----|----------|------------|-------------------------|
| 1 | 04/02 | BTC | LONG | −0.339% | **−3.39%** | $966.10 |
| 2 | 04/13 | DOT | SHORT | −3.498% | **+34.98%** | $1,304.02 |
| 3 | 04/14 | ETH | LONG | +0.170% | **+1.70%** | $1,326.18 |
| 4 | 04/16 | DOT | LONG | +1.205% | **+12.05%** | $1,485.96 |
| 5 | 04/17 | DOT | LONG | +3.544% | **+35.44%** | $2,012.64 |
| 6 | 04/19 00:00 | DOT | SHORT | −1.043% | **+10.43%** | $2,222.56 |
| 7 | 04/19 00:00 | POL | LONG | +1.240% | **+12.40%** | $2,498.16 |
| 8 | 04/19 20:00 | POL | LONG | +4.029% | **+40.29%** | $3,504.17 |
| 9 | 04/20 00:00 | BTC | LONG | −0.952% | **−9.52%** | $3,170.57 |
| 10 | 04/20 04:00 | POL | LONG | +0.991% | **+9.91%** | $3,485.31 |
| 11 | 04/20 16:00 | POL | SHORT | −2.583% | **+25.83%** | $4,385.63 |
| 12 | 04/21 00:00 | POL | LONG | +2.412% | **+24.12%** | $5,443.45 |
| 13 | 04/21 04:00 | POL | LONG | +0.318% | **+3.18%** | $5,616.49 |
| 14 | 04/21 08:00 | POL | LONG | +0.446% | **+4.46%** | $5,866.93 |
| 15 | 04/21 20:00 | BTC | LONG | −1.610% | **−16.10%** | $4,922.36 |
| 16 | 04/22 00:00 | POL | LONG | +0.381% | **+3.81%** | $5,109.80 |
| 17 | 04/23 12:00 | POL | LONG | −0.909% | **−9.09%** | $4,645.17 |
| 18 | 04/24 08:00 | POL | LONG | +0.228% | **+2.28%** | $4,751.26 |
| 19 | 04/29 04:00 | POL | LONG | +1.978% | **+19.78%** | $5,691.01 |
| 20 | 04/30 08:00 | POL | LONG | −0.611% | **−6.11%** | $5,343.46 |
| 21 | 04/30 12:00 | POL | LONG | +0.596% | **+5.96%** | $5,662.09 |
| 22 | 05/01 04:00 | POL | LONG | +1.537% | **+15.37%** | $6,532.30 |

**Scenario A total: $1,000 → $6,532 = +553.2%** over 29 days. 5 losing trades (3 BTC + 2 POL).

### Scenario B — Hold until predicted target prints (TP at |predicted_pct|)

Every trade prints within 24hr per observation. Return per trade = `|predicted_pct| × 10`.

**Scenario B total (22 trades): $1,000 → $7,422 = +642.2%** over 29 days. **Zero losing trades.**

### Scenario C — Hold until print, let winners run to 4hr close if overshooting

Hybrid: take-profit at `|predicted_pct|` minimum, but if the 4hr candle is already past target in the right direction, ride the full candle.

**Scenario C total: $1,000 → $20,611 = +1,961.1%** over 29 days. Zero losing trades, captures overshoots.

### Scenario comparison

| Scenario | Strategy | 16 trades | 22 trades | Losing Trades | Risk |
|----------|----------|-----------|-----------|---------------|------|
| A | Close at 4hr candle | +411.0% | **+553.2%** | 5 (3 BTC + 2 POL) | ⚠️ Multiple losers |
| B | TP at predicted target | +291.9% | **+642.2%** | 0 | ✅ Safest |
| C | Ride overshoots | +866.9% | **+1,961.1%** | 0 | ✅ Theoretical max |
| **50/50 Scale-Out (no BTC)** | **LEGACY STRATEGY** | +422.3% (13) | **+784.0% (19)** | **0** | **✅ Best risk-adjusted** |

**The 50/50 Scale-Out (no BTC) was the legacy strategy.** $1,000 → $8,840 in 29 days across 19 non-BTC trades. 17/19 riders capture value (9 overshoot, 8 partial), 2 breakeven stops. Non-BTC 4hr direction: 17/19 = 89.5%.

**The currently DEPLOYED strategy is the 50/50 Split (Half A + Half B)** — see [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — which is structurally similar but with both halves running to completion (no BE stop concept; Half B has its own TP order, Half A rides candle close).

---

## Stop-Loss Strategy: MAE Analysis

### MAE results — All 22 high-conviction trades

Ranked worst to best:

| # | Asset | Date | Dir | \|Predicted\| | MAE (raw) | MAE at 10x | MFE (raw) | MFE at 10x | Reward/Risk |
|---|-------|------|-----|--------------|-----------|-----------|-----------|-----------|-------------|
| 1 | **DOT** | 04/13 | SHORT | 1.13% | **−6.93%** | **−69.3%** | +2.56% | +25.6% | 0.37x |
| 2 | **POL** | 04/24 08:00 | LONG | 1.30% | **−4.30%** | **−43.0%** | +1.51% | +15.1% | 0.35x |
| 3 | **POL** | 04/29 04:00 | LONG | 1.20% | **−4.19%** | **−41.9%** | +2.47% | +24.7% | 0.59x |
| 4 | **POL** | 04/19 00:00 | LONG | 1.01% | **−2.81%** | **−28.1%** | +1.20% | +12.0% | 0.43x |
| 5 | **DOT** | 04/17 | LONG | 1.03% | **−2.61%** | **−26.1%** | +2.63% | +26.3% | 1.01x |
| 6 | **POL** | 04/19 20:00 | LONG | 0.95% | **−2.60%** | **−26.0%** | +6.55% | +65.5% | 2.52x |
| 7 | **ETH** | 04/14 | LONG | 0.70% | **−2.56%** | **−25.6%** | +2.22% | +22.2% | 0.87x |
| 8 | POL | 04/30 12:00 | LONG | 1.25% | −2.04% | −20.4% | +1.54% | +15.4% | 0.75x |
| 9 | POL | 04/20 16:00 | SHORT | 1.17% | −1.76% | −17.6% | +2.62% | +26.2% | 1.49x |
| 10 | DOT | 04/19 | SHORT | 1.14% | −1.41% | −14.1% | +3.01% | +30.1% | 2.13x |
| 11 | POL | 04/21 00:00 | LONG | 1.26% | −1.33% | −13.3% | +1.90% | +19.0% | 1.43x |
| 12 | POL | 04/23 12:00 | LONG | 1.06% | −1.16% | −11.6% | +2.86% | +28.6% | 2.47x |
| 13 | POL | 04/20 04:00 | LONG | 1.23% | −1.14% | −11.4% | +6.59% | +65.9% | 5.78x |
| 14 | POL | 05/01 04:00 | LONG | 0.96% | −1.11% | −11.1% | +3.19% | +31.9% | 2.87x |
| 15 | POL | 04/21 08:00 | LONG | 1.11% | −0.98% | −9.8% | +2.19% | +21.9% | 2.24x |
| 16 | BTC | 04/02 | LONG | 0.17% | −0.96% | −9.6% | +1.63% | +16.3% | 1.70x |
| 17 | POL | 04/22 00:00 | LONG | 1.09% | −0.72% | −7.2% | +1.55% | +15.5% | 2.15x |
| 18 | DOT | 04/16 | LONG | 0.98% | −0.60% | −6.0% | +8.02% | +80.2% | 13.39x |
| 19 | BTC | 04/21 20:00 | LONG | 0.12% | −0.54% | −5.4% | +4.95% | +49.5% | 9.17x |
| 20 | POL | 04/30 08:00 | LONG | 0.97% | −0.29% | −2.9% | +2.89% | +28.9% | 9.97x |
| 21 | BTC | 04/20 | LONG | 0.18% | −0.23% | −2.3% | +3.06% | +30.6% | 13.30x |
| 22 | POL | 04/21 04:00 | LONG | 1.10% | −0.04% | −0.4% | +3.28% | +32.8% | 82.0x |

### Key MAE statistics (22 trades)

| Metric | Raw | At 10x |
|--------|-----|--------|
| **Worst MAE** | −6.93% (DOT 04/13) | **−69.3%** |
| **Median MAE** | −1.24% | −12.4% |
| **Mean MAE** | −1.96% | **−19.6%** |
| **Best MFE** | +8.02% (DOT 04/16) | **+80.2%** |
| **Mean MFE** | +3.13% | +31.3% |
| **MFE/MAE ratio** | — | **1.60x** (favorable moves average 1.6x adverse moves) |

### -3% SL survival at 22 trades

The -3% cliff degraded slightly with the new POL trades (04/24 and 04/29):

| Stop-Loss | Trades Surviving | Stopped Out |
|-----------|-----------------|-------------|
| -2.0% | 15/22 (68%) | 7 |
| -2.5% | 15/22 (68%) | 7 |
| **-3.0%** | **19/22 (86.4%)** | **3** (DOT 04/13, POL 04/24, POL 04/29) |
| -5.0% | 21/22 (95.5%) | 1 (DOT 04/13) |
| -7.0% | 22/22 (100%) | 0 |

**The -3% SL cliff is no longer as clean as it was at 16 trades.** With 3 stop-outs in 22 trades (was 1 in 16), the SL is starting to bite. This is one of the reasons the 50/50 split was deployed — Half B locks in profit at the target so the entry doesn't need an SL on the full position.

---

## DOT 04/13: The Outlier Anatomy

| Metric | Value |
|--------|-------|
| Prediction | SHORT −1.13% |
| Entry price | $1.1755 |
| Worst adverse move | **−6.93%** (price rose ~$0.081 above entry before reversing) |
| MAE at 10x | **−69.3%** (would have lost 69% of position value mid-trade) |
| Eventually printed | ✅ Yes — price eventually fell 2.56% below entry |
| Reward/Risk ratio | **0.37x** (terrible — risked 6.93% to make 2.56%) |

This is the "hold until print" nightmare scenario — right about direction, catastrophic about the path. At 10x, watching a position drop -69% before recovering is a near-liquidation event on HyperLiquid (~10% liq distance) and a significant scare on BYDFi (~9.2% liq distance, ~25% buffer to liquidation from -69% MAE).

---

## Scale-Out Analysis (Legacy Reference)

The legacy 50/50 scale-out backtest is preserved here for context. It is now superseded by the deployed 50/50 split — see [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md).

### Trade-by-trade: legacy 50/50 Scale-Out results

| # | Asset | Date | TP Half (50%) | Rider Half (50%) | Blended 10x Return | Bankroll |
|---|-------|------|---------------|------------------|--------------------|----------|
| 1 | BTC | 04/02 | +1.7% (target) | 0% (BE stop) | **+0.8%** | $1,008 |
| 2 | **DOT** | **04/13** | **+11.3% (target)** | **+35.0% (overshoot!)** | **+23.1%** | **$1,242** |
| 3 | ETH | 04/14 | +7.0% (target) | +1.7% (partial) | **+4.4%** | $1,296 |
| 4 | DOT | 04/16 | +9.8% (target) | +12.1% (overshoot!) | **+10.9%** | $1,437 |
| 5 | DOT | 04/17 | +10.3% (target) | +35.4% (overshoot!) | **+22.9%** | $1,767 |
| 6 | DOT | 04/19 | +11.4% (target) | +10.4% (partial) | **+10.9%** | $1,959 |
| 7 | POL | 04/19 00 | +10.1% (target) | +12.4% (overshoot!) | **+11.3%** | $2,180 |
| 8 | POL | 04/19 20 | +9.5% (target) | +40.3% (overshoot!) | **+24.9%** | $2,722 |
| 9 | BTC | 04/20 | +1.8% (target) | 0% (BE stop) | **+0.9%** | $2,746 |
| 10 | POL | 04/20 04:00 | +12.3% (target) | +9.9% (partial) | **+11.1%** | $3,051 |
| 11 | POL | 04/20 16:00 | +11.7% (target) | +25.8% (overshoot!) | **+18.8%** | $3,624 |
| 12 | POL | 04/21 00:00 | +12.6% (target) | +24.1% (overshoot!) | **+18.3%** | $4,289 |
| 13 | POL | 04/21 04:00 | +11.0% (target) | +3.2% (partial) | **+7.1%** | $4,593 |
| 14 | POL | 04/21 08:00 | +11.1% (target) | +4.5% (partial) | **+7.8%** | $4,950 |
| 15 | BTC | 04/21 20:00 | +1.2% (target) | 0% (BE stop) | **+0.6%** | $4,980 |
| 16 | POL | 04/22 00:00 | +10.9% (target) | +3.8% (partial) | **+7.3%** | $5,346 |
| 17 | POL | 04/23 12:00 | +10.6% (target) | 0% (BE stop) | **+5.3%** | $5,630 |
| 18 | POL | 04/24 08:00 | +13.0% (target) | +2.3% (partial) | **+7.6%** | $6,061 |
| 19 | POL | 04/29 04:00 | +12.0% (target) | +19.8% (overshoot!) | **+15.9%** | $7,025 |
| 20 | POL | 04/30 08:00 | +9.7% (target) | 0% (BE stop) | **+4.8%** | $7,365 |
| 21 | POL | 04/30 12:00 | +12.5% (target) | +6.0% (partial) | **+9.2%** | $8,044 |
| 22 | POL | 05/01 04:00 | +9.6% (target) | +15.4% (overshoot!) | **+12.5%** | $9,049 |

**Legacy 50/50 Scale-Out total: $1,000 → $9,049 = +804.9% over 29 days. ZERO losses, ZERO stop-outs.**

### Rider outcome breakdown (all 22 trades — legacy)

| Rider Outcome | Count | When It Happens |
|---------------|-------|-----------------|
| **Overshoot** (rider > TP) | **9/22** | Actual exceeds predicted target |
| **Partial** (rider < TP, same dir) | **8/22** | Correct direction but 4hr close less than target |
| **Breakeven stop** (rider = 0) | **5/22** | 3 BTC + 2 POL (04/23, 04/30 08:00) |

The rider adds value **17 out of 22 times**. Non-BTC: 17/19 riders capture value (9 overshoot + 8 partial), 2 breakeven stops.

---

## `direction_correct` Column Anomaly

The Supabase `direction_correct` column shows **5/10 = 50%** on the first 10 trades, which contradicts the actual data (8/10 = 80% directional match by sign). This anomaly has not been re-examined for trades 11-22.

**Recommendation:** Audit the `enrich_*_predictions.py` scripts for the `direction_correct` calculation logic. The raw directional signal (sign match) is 80% on 4hr and 100% on 24hr — much better than what this column reports.

---

## Summary Stats (Updated 2026-05-01)

| Metric | Value |
|--------|-------|
| Total high-conviction signals | **22** |
| Assets with signals | 4 of 5 (no SOL yet) |
| 24hr print rate | **100% (22/22)** |
| Median time to print (TTP) | **6.0 hours** |
| Mean TTP | **7.3 hours** |
| Avg predicted magnitude | 0.91% |
| Avg MFE (24hr window) | 3.13% |
| Avg MAE (worst drawdown) | -1.96% |
| Overshoot ratio (MFE/predicted) | 3.5x |
| Most active asset | **POL (14 signals, 64%)** |
| Fastest print | DOT 04/16, BTC 04/02, BTC 04/20 (1 hr each) |
| Slowest print | DOT 04/13 (21 hrs) |
| Best single MFE | DOT 04/16 (+8.02% = +80.2% at 10x) |
| Date range | 2026-04-02 .. 2026-05-01 (29 days) |
| 4hr direction (non-BTC) | **17/19 = 89.5%** |
| -3% SL survival | **19/22 = 86.4%** |
| Signal frequency | ~0.76/day across all assets |
| **Compounding P/L (legacy 50/50 Scale-Out, no BTC)** | **+784.0%** on 19 trades (zero losses) |
| **Deployed strategy** | 50/50 Split (Half A + Half B) — see [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) |

---

## MAE / TTP queries (preserved for re-runs)

### MAE query

```sql
WITH high_conviction AS (
  SELECT 'BTC' AS asset, prediction_time, predicted_change_pct AS predicted_pct
  FROM btc_predictions WHERE is_high_conviction = TRUE
  UNION ALL
  SELECT 'ETH', prediction_time, predicted_change_pct FROM eth_predictions WHERE is_high_conviction = TRUE
  UNION ALL
  SELECT 'SOL', prediction_time, predicted_change_pct FROM sol_predictions WHERE is_high_conviction = TRUE
  UNION ALL
  SELECT 'DOT', prediction_time, predicted_change_pct FROM dot_predictions WHERE is_high_conviction = TRUE
  UNION ALL
  SELECT 'POL', prediction_time, predicted_change_pct FROM pol_predictions WHERE is_high_conviction = TRUE
),
candles AS (
  SELECT 'BTC' AS asset, date AS time_open, open, high, low, close FROM btc_candles_1hr
  UNION ALL
  SELECT 'ETH', date AS time_open, open, high, low, close FROM eth_candles_1hr
  UNION ALL
  SELECT 'SOL', to_timestamp(time_unix) AS time_open, open, high, low, close FROM sol_candles_1hr
  UNION ALL
  SELECT 'DOT', to_timestamp(time_unix) AS time_open, open, high, low, close FROM dot_candles_1hr
  UNION ALL
  SELECT 'POL', to_timestamp(time_unix) AS time_open, open, high, low, close FROM pol_candles_1hr
),
entry_prices AS (
  SELECT hc.*, c.close AS entry_price
  FROM high_conviction hc
  JOIN candles c ON c.asset = hc.asset AND c.time_open = hc.prediction_time
),
excursions AS (
  SELECT
    ep.asset, ep.prediction_time, ep.predicted_pct, ep.entry_price,
    CASE WHEN ep.predicted_pct > 0 THEN 'LONG' ELSE 'SHORT' END AS direction,
    c.time_open AS candle_time, c.low, c.high, c.close,
    CASE
      WHEN ep.predicted_pct > 0 THEN ((c.low - ep.entry_price) / ep.entry_price) * 100
      ELSE ((ep.entry_price - c.high) / ep.entry_price) * 100
    END AS adverse_pct,
    CASE
      WHEN ep.predicted_pct > 0 THEN ((c.high - ep.entry_price) / ep.entry_price) * 100
      ELSE ((ep.entry_price - c.low) / ep.entry_price) * 100
    END AS favorable_pct
  FROM entry_prices ep
  JOIN candles c ON c.asset = ep.asset
    AND c.time_open > ep.prediction_time
    AND c.time_open <= ep.prediction_time + INTERVAL '24 hours'
)
SELECT
  asset, prediction_time, predicted_pct, direction, entry_price,
  MIN(adverse_pct) AS max_adverse_excursion_pct,
  MAX(favorable_pct) AS max_favorable_excursion_pct,
  MIN(adverse_pct) * 10 AS mae_at_10x_leverage,
  MAX(favorable_pct) * 10 AS mfe_at_10x_leverage
FROM excursions
GROUP BY asset, prediction_time, predicted_pct, direction, entry_price
ORDER BY prediction_time;
```

---

## Related Docs

- [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — deployed 50/50 split strategy
- [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) — how the strategy changed v1 → v5
- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — model roster and deployment state

---

*Data source: Supabase `btc_predictions`, `eth_predictions`, `sol_predictions`, `dot_predictions`, `pol_predictions` — `WHERE is_high_conviction = TRUE`. MAE/MFE from 1hr candle join (24hr window). TTP from hourly target-hit check. Last updated 2026-05-01.*
