# Local Training Status — Master Timeline & Model Roster

> **Doc refresh:** 2026-05-08 (initial) · **2026-05-09 (ZEC 200t added — promoted to READY)** · **2026-05-10 (Viable-8 batch complete: EOS/FLOW/KNC READY, 1INCH CANDIDATE, ALGO/DASH/PEPE/FXS SHELVED)** · **Data window:** 2026-04-02 → 2026-05-01 (22 trades, all printed)
> **Purpose:** Single source of truth for which models exist, where they are in the deploy pipeline, what's running on the VPS, and the full chronological decision log.
> **Related docs:** [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) · [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) · [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) · [`BOT_STATUS.md`](BOT_STATUS.md)

---

## Current State (as of 2026-05-10)

**4 DEPLOYED · 7 READY · 3 CANDIDATES · 2 SHELVED-AT-200t · 1 LEGACY**

| Status | Models | Notes |
|--------|--------|-------|
| **DEPLOYED (live, traded)** | ETH, SOL, DOT, POL | All 4hr `q50_lowreg` (ETH also has two-stage A/B) |
| **DEPLOYED (legacy, dashboard only)** | BTC | 0/3 high-conviction direction; deprecated for trading 2026-04-20 |
| **READY TO DEPLOY** | FIL, SNX, CHZ, ZEC, **EOS** *(new 2026-05-10)*, **FLOW** *(new 2026-05-10)*, **KNC** *(new 2026-05-10)* | All passed 200-trial WF — see [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) |
| **CANDIDATES (200t WF done)** | SAND, XTZ, **1INCH** *(new 2026-05-10)* | 4/6 ROBUST; 1INCH holdout PF marginal but WF confirms signal |
| **SHELVED at 200t** | MKR, **ALGO** *(new)* | Both degraded below PF=1.0 at 200 trials |
| **TOTAL DISTINCT COINS TESTED** | **49** | 41 legacy + 8 from viable-8 batch |

Tradeable basket: **ETH · SOL · DOT · POL** (high-conviction only, `|predicted_pct| >= 0.50%`)

---

## Deployed Models — Production Snapshot

| Asset | Model file | Threshold | WF result (best variant) | Holdout PF | Sector | Live since |
|-------|-----------|-----------|--------------------------|-----------|--------|-----------|
| **ETH** | `eth_q50_baseline.json` + `eth_two_stage_*.json` (A/B) | **0.682%** | **6/6 ROBUST**, avg PF **1.775** (q50_lowreg WF, baseline deployed) | 1.140 | L1 | 2026-04-12 |
| **SOL** | `sol_q50_lowreg.json` | **1.053%** | **5/6 ROBUST**, avg PF **2.141** | **1.790** | L1 | 2026-04-15 |
| **DOT** | `dot_q50_lowreg.json` | **0.918%** | **6/6 ROBUST**, avg PF 1.414 (lowreg) | 1.295 (lowreg) / 1.619 (pseudohuber, not deployed) | L1 (Polkadot) | 2026-04-15 |
| **POL** | `matic_q50_lowreg.json` (Kraken pair: `POLUSD`) | **0.941%** | **5/5 ROBUST**, avg PF **1.253** (W6 has no test data) | 1.213 | L2 (Polygon) | 2026-04-15 |
| **BTC** *(legacy)* | `xgb_q50_lowreg.json` | 0.12% | 2/6 FRAGILE, avg PF 0.984 | 1.303 | L1 | 2026-03-29 (predictions only, not traded since 2026-04-20) |

**Why BTC was deprecated:** 0/3 on 4hr direction in live trading (3 high-conviction signals, all closed wrong way), threshold too tight to clear fees, FRAGILE walk-forward across regimes. Pipeline keeps running for the dashboard.

---

## Ready-to-Deploy Models

These seven models passed 200-trial Optuna optimization + 200-trial 6-fold walk-forward. See [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md).

| Asset | Model file | Threshold (signal) | 200t WF | 200t holdout PF | Sector | Why it qualified |
|-------|-----------|--------------------|---------|-----------------|--------|-----------------|
| **FIL** | `models/fil_q50_lowreg.json` | **0.842%** | **5/6 ROBUST**, avg PF **1.550** | 0.988 | Storage | 200t IMPROVED over 20t; worst window -15.77% but recovered |
| **SNX** | `models/snx_q50_lowreg.json` | **1.347%** | **6/6 ROBUST**, avg PF **1.452** | **1.665** (+138% PnL) | DeFi/Synthetics | Zero losing windows; worst window only +4.08% PnL |
| **CHZ** | `models/chz_q50_lowreg.json` | **0.576%** | **6/6 ROBUST**, avg PF **1.291** | **3.970** (+29% PnL) | Sports/fan tokens | Highest holdout PF historically; very selective (1.95% trade rate) |
| **ZEC** | `models/zec_q50_lowreg.json` | **1.133%** | **5/6 ROBUST**, avg PF **1.384** | **1.207** (+134% PnL) | Privacy | 200t doubled smoke PnL; 20,062 bars (deepest dataset in program) |
| **EOS** *(2026-05-10)* | `models/eos_q50_lowreg.json` | TBD | **5/5 ROBUST**, avg PF **1.336** | **1.258** (+45.0%) | L1 (legacy) | Clean result; 5/5 evaluated windows all profitable; worst PF=1.033 |
| **FLOW** *(2026-05-10)* | `models/flow_q50_lowreg.json` | TBD | **5/6 ROBUST**, avg PF **1.374** | **1.680** (+79.4%) | L1/NFT (Dapper) | Best holdout PnL of viable-8 batch; worst W1 barely missed (PF=0.995) |
| **KNC** *(2026-05-10)* | `models/knc_q50_lowreg.json` | TBD | **6/6 ROBUST**, avg PF **2.402** | **1.334** (+50.4%) | DeFi DEX (Kyber) | **Best WF result of entire program** — perfect 6/6 with avg PF 2.4; worst PF=1.070 |

---

## 200-Trial Candidates (not yet promoted)

These three passed the WF screening at 4/6 ROBUST.

| Asset | WF | Avg PF | Holdout PF | Bars (4h) | Sector | Notes |
|-------|----|----|-----|-----------|--------|-------|
| **SAND** | 4/6 ROBUST | 1.153 | 1.110 (+13% PnL, 135 trades) | 10,100 | Metaverse | Awaiting 200t optimization run |
| **XTZ** | 4/6 ROBUST | — | — | — | L1 (Tezos) | Awaiting 200t optimization run |
| **1INCH** *(2026-05-10)* | 4/6 ROBUST | 1.200 | 0.897 (-16.7%, 182 trades) | 9,582 | DeFi aggregator | Holdout PF<1.0 but WF rescued it; worth 200t re-run on fresh seed |
| **XTZ** | 4/6 ROBUST | 1.051 | PF 1.031, +6% PnL, 161 trades | 15,784 | L1 (Tezos) | Marginal — avg PF barely above 1, may not survive 200t scrutiny |

---

## Shelved Models (decision log)

| Asset | When | Reason | Don't retry unless… |
|-------|------|--------|---------------------|
| **MKR** | 2026-05-08 | 200-trial WF degraded to **3/5 FRAGILE** (avg PF 1.178, avg PnL -1.63%). At 20t was 4/5 ROBUST avg PF 1.273. The 200t Optuna over-fit aggressive trade settings — Window 1 went from PF 1.227 (70 trades) to PF 0.661 (224 trades, **-54.83% PnL**). Window 6 unevaluable (data ends 2025-06-30). | Try smaller-capacity model (lower `max_depth`, fewer trees) to fight overfit; revisit when 2025 H2+ data lands |
| **MELANIA, SHIB, DOGE, AVAX, LTC** | 2026-04 | Smoke PF < 1.0 — no signal | Retry only if features.py meaningfully changes |
| **ATOM, UNI, NEAR, OP, AAVE, ARB, FET** | 2026-04 / 2026-05 | Smoke PF < 1.0 | ditto |
| **INJ, RENDER, STX, SUI, SEI, PENDLE, CRV, KAVA, GRT, IMX, MANA, ENJ, COMP** | 2026-05 | Smoke PF < 1.0 (or PF > 1.0 but DA < 52% AND PnL < +20%) | ditto |
| **XRP** | 2026-04 | PF 1.028 but 37.2% trade rate = noise / over-trading | Skip — it doesn't have selective signal |
| **ADA, LINK** | 2026-04 | Smoke PF > 1.0 but WF screening 3/6 FRAGILE (LINK's smoke was statistical noise from 11 trades) | Skip |
| **TIA** | 2026-05-08 | WF script raised "no finite returns for threshold" — only 4,752 4h bars starting 2023-10-31, fixed 2023 H1 window has zero pre-test data | Need a custom shorter-history WF (3-fold rolling on 2024-2025) — TIA's smoke (PF 1.0, marginal) doesn't justify the special case yet |

Full table: [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md).

---

## Cron Schedule (UTC, on VPS — all 5 pipelines LIVE)

```
BTC pipeline (LIVE since 2026-03-29) — predictions for dashboard, NOT traded:
  :00 (every 4hr)    predict.py                    -> btc_predictions (1 row)
  :02 (every hour)   backfill_1hr_candles.py       -> btc_candles_1hr
  :20 (every hour)   enrich_predictions.py         -> btc_predictions (updates actuals)

ETH pipeline (LIVE since 2026-04-12):
  :03 (every hour)   backfill_eth_1hr_candles.py   -> eth_candles_1hr
  :04 (every 4hr)    predict_eth.py                -> eth_predictions (2 rows: baseline + two-stage)
  :22 (every hour)   enrich_eth_predictions.py     -> eth_predictions (updates actuals, both A/B)

SOL pipeline (LIVE since 2026-04-15):
  :05 (every hour)   backfill_sol_1hr_candles.py   -> sol_candles_1hr
  :06 (every 4hr)    predict_sol.py                -> sol_predictions (1 row)
  :24 (every hour)   enrich_sol_predictions.py     -> sol_predictions (updates actuals)

DOT pipeline (LIVE since 2026-04-15):
  :07 (every hour)   backfill_dot_1hr_candles.py   -> dot_candles_1hr
  :08 (every 4hr)    predict_dot.py                -> dot_predictions (1 row)
  :26 (every hour)   enrich_dot_predictions.py     -> dot_predictions (updates actuals)

POL pipeline (LIVE since 2026-04-15 — uses POLUSD after Polygon rebrand):
  :09 (every hour)   backfill_matic_1hr_candles.py -> matic_candles_1hr
  :10 (every 4hr)    predict_matic.py              -> matic_predictions (1 row)
  :28 (every hour)   enrich_matic_predictions.py   -> matic_predictions (updates actuals)

PLANNED (after deploy this week):
  :11/:12/:30   FIL pipeline    -> fil_predictions
  :13/:14/:32   SNX pipeline    -> snx_predictions
  :15/:16/:34   CHZ pipeline    -> chz_predictions
```

---

## Full Project Timeline (decision log — DO NOT renumber)

> Step numbers are referenced by other systems and must remain stable. Append-only.

1. ✅ Full XGBoost 1hr training (7 exp × 200 trials) — all unprofitable
2. ✅ Strategic pivot to 4-hour horizon
3. ✅ 4hr pipeline conversion + smoke test (PF 1.19 with 10 trials)
4. ✅ Full XGBoost 4hr training (PF 1.303, +9.4% PnL)
5. ✅ Two-stage fix + LSTM + Transformer (9 models total)
6. ✅ `predict.py` created, Kraken API integrated (not Binance — VPS is US, Binance geo-blocks)
7. ✅ Deployed BTC to Hostinger VPS — first prediction `2026-03-29T04:00:00Z`
8. ✅ Backfill + enrichment pipeline added
9. ✅ Walk-forward validation BTC (20 trials) — FRAGILE, regime-dependent
10. ✅ Multi-asset exploration — LTC (no signal), AVAX (no signal), SOL (PF 1.22), ETH smoke (PF 1.797 at 10 trials)
11. ✅ ETH full 200-trial training — 5/7 experiments profitable, best PF 1.14
12. ✅ ETH walk-forward (20 trials) — **ROBUST, 6/6 windows profitable, avg PF 1.775**
13. ✅ ETH deployment package prepared, model files copied to CryptoInnovateLabs
14. ✅ ETH Supabase tables created (`eth_predictions`, `eth_candles_1hr`) with RLS
15. ✅ **ETH deployed to VPS — all 3 dry-runs exit 0, cron active (2026-04-12)**
16. ✅ **`features.py` bias audit: CLEAN** — no `.shift(-N)`, no `center=True`, no leakage
17. ✅ **ETH v2 experiment (SHAP + funding/OI): holdout PF 1.354 but walk-forward 3/6 FRAGILE — not deployed**
18. ✅ **AVAX smoke test: PF 0.955 — no signal, abandoned**
19. ✅ **SOL smoke test: PF 1.22 at 10 trials — signal found**
20. ✅ **SOL full 200-trial training: PF 1.79, best holdout of any asset (~2h 9m on RTX 4090)**
21. ✅ **SOL walk-forward (20 trials): 5/6 ROBUST, avg PF 2.141 — highest avg WF PF of any asset**
22. ✅ **Batch smoke tests round 1: SHIB (no), MELANIA (no), DOGE (no), ADA (smoke yes, WF 3/6 FRAGILE), LINK (smoke yes, WF 3/6 FRAGILE), DOT (smoke yes, WF 4/6 ROBUST)**
23. ✅ **DOT full 200-trial training: PF 1.619 (pseudohuber), 6/7 experiments profitable, 6/6 ROBUST walk-forward**
24. ✅ **SOL + DOT deployment scripts created in CIL** — predict, backfill, enrich scripts + Supabase tables provisioned
25. ✅ **Batch smoke tests round 2: XRP (PF 1.028, weak), ATOM (no signal), MATIC (PF 1.276, signal), UNI (no signal), NEAR (no signal)**
26. ✅ **MATIC full 200-trial training: PF 1.315 (multiq), 6/7 experiments profitable (~85 min on RTX 4090)**
27. ✅ **MATIC walk-forward lowreg (20 trials): 5/5 ROBUST, avg PF 1.253**
28. ✅ **MATIC walk-forward multiq (20 trials): 3/5 FRAGILE — higher avg PF (1.374) but fails 2 windows. Decision: deploy lowreg.**
29. ✅ **`walk_forward_asset.py --experiment` flag added (supports `q50_lowreg` and `multiq_avg`)**
30. ✅ **MATIC deployment: scripts created, dashboard wired (CoinGecko `matic-network`), Supabase migration 030, VPS Next.js deployed**
31. ✅ **VPS deploy: git pull succeeded, npm ci + build + PM2 restart (2026-04-15). PM2 sudo fix applied to `vps-deploy.sh` (not committed to git).**
32. ✅ **SOL + DOT + MATIC cron activated on VPS (2026-04-15). All 5 pipelines LIVE.**
33. ✅ **Supabase migration 030 applied — `matic_predictions` + `matic_candles_1hr` tables created.**
34. ✅ **MATIC -> POL Kraken rebrand fix: `MATICUSD -> POLUSD` in 4 files. Manual run verified — prediction inserted + 720 candles backfilled.**
35. ✅ **High-conviction analysis (8 trades): 8/8 correct, 100% print rate within 24hr. BTC excluded from trading.**
36. ✅ **Live trading validation: +40% on 4 manual trades using high-conviction signals (2026-04-15..20).**
37. ✅ **DOT weekly smoke test: 297 weekly bars from Kraken (2020-08 -> 2026-04), 111 rows after features, threshold 6.33%. PF 0.69 — NO SIGNAL.**
38. ✅ **DOT 3D (72hr) smoke test: 654 bars -> 468 usable -> 47-bar holdout, threshold 3.88%. INCONCLUSIVE (3-15 trades per seed).**
39. ✅ **DOT 2D (48hr) smoke test: 981 bars -> 795 usable -> 80-bar holdout, threshold 3.63%. INCONCLUSIVE (1-4 trades per seed).**
40. ✅ **DOT 1D (24hr) smoke test: 1,962 bars -> 1,776 usable -> 178-bar holdout, threshold 2.53%. PROMISING (PF 2.65 seed 42, 20 trades, +45% PnL).**
41. ✅ **DOT 8hr smoke test: 5,884 bars -> 5,698 usable -> 570-bar holdout, threshold 1.38%. PF 1.33 on both seeded runs — best consistency of any new timeframe.**
42. ✅ **DOT 16hr smoke test: 2,942 bars -> 2,756 usable -> 276-bar holdout, threshold 1.97%. Weak.**
43. ✅ **DOT 1D 50-trial: trades collapsed to 3-4. PF looks high but meaningless. DEAD.**
44. ✅ **DOT 8hr 50-trial: PF collapsed from 1.33/1.33 to 0.68/1.34/0.94. DEAD.**
45. ✅ **Multi-timeframe conclusion: 4hr is the sweet spot for the 75-feature technical pipeline. All longer timeframes (8hr, 16hr, 1D, 2D, 3D, weekly) failed or are inconclusive.**
46. ✅ **Full 16-trade analysis: 16/16 = 100% print rate, median TTP 5.5h, +422.3% compounding. See [`results_analysis.md`](results_analysis.md).**
47. ✅ **Macro data infrastructure built: `macro-features/` folder, FRED + yfinance + CoinGecko + Fear & Greed. Glassnode dropped ($999/mo). See [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md).**
48. ✅ **Macro data: FRED API key regenerated. EDA inconclusive — macro features failed for 1D predictions.**
49. ✅ **22-trade analysis update (2026-05-01): 22/22 = 100% print rate, median TTP 6.0h. Strategy: DCA -2% + ride overshoots = +3,618% on 19 non-BTC trades. 50/50 split (Half A ride + Half B TP at target) chosen for deployment. See [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md).**
50. ✅ **Trading bot MVP built (HyperLiquid SDK initially, switched to BYDFi): signal poller, position tracker, heartbeat, candle checker, order manager, reconciliation, kill switches, Telegram. Compiles clean. Not yet live.**
51. ✅ **Smoke test batch 1 (5 coins): OP (NO), AAVE (NO), ARB (NO), FIL (YES — PF 1.635, +83%), FET (NO). FIL promoted to walk-forward.**
52. ✅ **FIL walk-forward (20 trials): 5/6 ROBUST, avg PF 1.363. FIL 200-trial WF: 5/6 ROBUST, avg PF 1.550 (IMPROVED). Threshold 0.842%. DEPLOY.**
53. ✅ **Smoke test batch 2 (20 coins): TIA, INJ, RENDER, STX, SUI, SEI, PENDLE, CRV, SNX, KAVA, GRT, IMX, MANA, SAND, ENJ, CHZ, COMP, MKR, ZEC, XTZ. Winners: TIA (marginal), SNX, SAND, CHZ, MKR, ZEC, XTZ.**
54. ✅ **20-trial WF screening: SNX 5/6, CHZ 5/6, MKR 4/5, ZEC 4/6, SAND 4/6, XTZ 4/6, TIA failed (data range).**
55. ✅ **SNX 200-trial: 6/6 ROBUST (upgraded from 5/6), avg PF 1.452, holdout PF 1.665. Best WF result in program. Threshold 1.347%. DEPLOY.**
56. ✅ **CHZ 200-trial: 6/6 ROBUST (upgraded from 5/6), avg PF 1.291, holdout PF 3.970. Threshold 0.576%. DEPLOY.**
57. ✅ **MKR 200-trial: 3/5 FRAGILE (DEGRADED from 4/5), avg PF 1.178, avg PnL -1.63%. Window 1 went from PF 1.227 to PF 0.661 with -54.83% PnL on 224 trades — classic 200t overfit. SHELVE.**
58. ✅ **Documentation overhaul (2026-05-08): created `documentation/` folder with 11 markdown docs + interactive HTML dashboard (`index.html`). Single source of truth for the project — refreshed every model run.**
59. ✅ **`cil-documentation` private GitHub repo created (2026-05-09): https://github.com/besniksylajdataeng-blip/cil-documentation. Every doc update from now on is committed + pushed.**
60. ✅ **ZEC 200-trial (2026-05-09): training PF **1.207** (517 trades, +134% PnL — DOUBLE the 10t smoke). WF **5/6 ROBUST** (upgraded from 4/6), avg PF **1.384**. Worst window: W3 2024 H1 PF 0.787, -22.6% on 141 over-traded bars — meaningful but not MKR-cliff. **DEPLOY.** Threshold 1.133%, sector Privacy.**
61. ✅ **264-coin smoke batch (2026-05-09): Ran 10-trial q50_lowreg 4hr smoke tests on all 264 untested coins from Kraken_OHLCVT/master_q4/. 165 "signals" flagged (PF>1.0 AND DA>52% OR PnL>+20%). All batch results appended to docs + committed to cil-documentation repo.**
62. ✅ **Signal triage (2026-05-09): Manual review of 165 signals. 8 DEFINITE YES, 8 BORDERLINE, 149 SKIP. Triage section added to COIN_SCREENING_RESULTS.md. Dead/exploited tokens, Polkadot micro-caps, Solana micro-caps, statistical noise (<30 trades), PF<1.15 all culled.**
63. ✅ **EOS 200-trial + WF (2026-05-10): 200t holdout PF=1.258, PnL=+45.0%, 170 trades. WF **5/5 ROBUST**, avg PF=1.336, worst window PF=1.033. Sector: L1 legacy. **READY.** High-conviction threshold computed.**
64. ✅ **DASH 200-trial + WF (2026-05-10): 200t holdout PF=0.899, PnL=-53.1%, 353 trades. Severe degradation from smoke 1.155. WF **1/6 FRAGILE**, avg PF=0.863, worst PF=0.586. **SHELVED.** Note: highest smoke trade count but failed worst of any viable-8 coin.**
65. ✅ **1INCH 200-trial + WF (2026-05-10): 200t holdout PF=0.897 (below 1.0) but WF **4/6 ROBUST**, avg PF=1.200, worst PF=0.936. Holdout split hit a difficult regime; WF tells the full story. Sector: DeFi aggregator. **CANDIDATE.** Run 200t again or deploy with tight threshold.**
66. ✅ **PEPE 200-trial + WF (2026-05-10): 200t holdout PF=0.811, 61 trades. WF errored (ValueError: No finite returns for threshold) — only 5,759 bars, too shallow for 6-fold WF with 200t per window. **SHELVED.** Note: data depth lesson — 5-6K bars is insufficient for this pipeline.**
67. ✅ **FLOW 200-trial + WF (2026-05-10): 200t holdout PF=1.680, PnL=+79.4%, 144 trades. WF **5/6 ROBUST**, avg PF=1.374, worst W1 (2023 H1) PF=0.995 (essentially breakeven). Sector: L1/NFT (Dapper). **READY.** Best holdout PnL of viable-8 batch.**
68. ✅ **FXS 200-trial + WF (2026-05-10): 200t holdout PF=1.136, PnL=+13.8%, 93 trades. WF **2/6 FRAGILE**, avg PF=1.110, worst PF=0.793. Smoke PF 1.676 was misleading — underlying signal is unstable. **SHELVED.**
69. ✅ **KNC 200-trial + WF (2026-05-10): 200t holdout PF=1.334, PnL=+50.4%, 166 trades. WF **6/6 ROBUST**, avg PF=2.402, worst PF=1.070. Best WF result of the entire program to date. Sector: DeFi DEX (Kyber). **READY.**
70. **NOW -> Deploy EOS + FLOW + KNC (3 new READY). Run SAND + XTZ + 1INCH 200t confirmations. Await green light for BORDERLINE batch (BCH, SUSHI, GNO, LRC, QTUM, STORJ, YFI, WAVES).**

---

## Multi-Timeframe Summary (DOT, completed 2026-04-22)

| Timeframe | Bars | Usable | Holdout | Threshold | Best PF (10t) | 50t Result | Trades | Verdict |
|-----------|------|--------|---------|-----------|---------------|------------|--------|---------|
| **4hr** | 11,765 | ~10,000 | ~1,000 | 0.92% | **1.619** | **DEPLOYED** | 183 | **DEPLOYED — ROBUST** |
| 8hr | 5,884 | 5,698 | 570 | 1.38% | 1.33 | 0.68/1.34/0.94 | 35-70 | Dead (10t mirage, 50t collapsed) |
| 16hr | 2,942 | 2,756 | 276 | 1.97% | 1.16 | not run | 0-68 | Dead (weak/mixed) |
| 1D | 1,962 | 1,776 | 178 | 2.53% | 2.65 | 3-4 trades only | 7-20 | Dead (50t over-optimized to not trade) |
| 2D | 981 | 795 | 80 | 3.63% | 3.01 | not run | 1-4 | Dead (too few trades) |
| 3D | 654 | 468 | 47 | 3.88% | 236.8 | not run | 3 | Dead (too few trades) |
| Weekly | 297 | 111 | 22 | 6.33% | 0.69 | not run | — | Dead (no signal) |

**Conclusion:** The 75-feature technical pipeline is specifically tuned for 4hr microstructure. Longer timeframes need fundamentally different features (macro, on-chain, sentiment) — see [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md).

---

## Production Deployment Details

### VPS Info

| Component | Detail |
|-----------|--------|
| **Server** | Hostinger KVM 2 — `YOUR_VPS_HOSTNAME` (`YOUR_VPS_IP`) |
| **OS** | Ubuntu 24.04 LTS |
| **App path** | `/var/www/crypto-innovate-labs/prediction_models/` |
| **Python** | venv at `prediction_models/.venv/` |
| **Data source** | Kraken API (`XBTUSD`, `XETHZUSD`, `SOLUSD`, `DOTUSD`, `POLUSD`) |
| **Fee** | 0.04% round-trip (maker) |

### Production Scripts (LIVE)

| Script | Asset | Writes To | Status |
|--------|-------|-----------|--------|
| `predict.py` | BTC | `btc_predictions` | LIVE (dashboard only) |
| `predict_eth.py` | ETH | `eth_predictions` (2 rows: baseline + two-stage) | LIVE |
| `predict_sol.py` | SOL | `sol_predictions` | LIVE |
| `predict_dot.py` | DOT | `dot_predictions` | LIVE |
| `predict_matic.py` | POL | `matic_predictions` (POLUSD) | LIVE |
| `backfill_*_1hr_candles.py` × 5 | each | `*_candles_1hr` | LIVE |
| `enrich_*_predictions.py` × 5 | each | `*_predictions` (updates) | LIVE |

### Verification commands

```bash
# Cron status
systemctl is-active cron
crontab -l

# Per-asset logs
cat /var/www/crypto-innovate-labs/prediction_models/logs/predict_{btc,eth,sol,dot,matic}.log
cat /var/www/crypto-innovate-labs/prediction_models/logs/backfill_*_1hr.log
cat /var/www/crypto-innovate-labs/prediction_models/logs/enrich_*.log
```

### Architecture (live production)

```
LOCAL PC (RTX 4090) — TRAINING ONLY
  Train models -> deploy winners to VPS
        |
        v
HOSTINGER KVM 2 (YOUR_VPS_IP) — LIVE INFERENCE
  /var/www/crypto-innovate-labs/prediction_models/
  5 cron pipelines (BTC, ETH, SOL, DOT, POL — see schedule above)
  Also runs cryptoinnovatelabs.com (Next.js + PM2)
        |
        v
SUPABASE (free tier)
  {asset}_predictions + {asset}_candles_1hr  for btc/eth/sol/dot/matic
        |
        v
DASHBOARD (cryptoinnovatelabs.com)
  BTC, ETH, SOL, DOT, POL — live asset selector, predictions, charts
```

---

## Live Trading Window — Headline Numbers (2026-04-02 .. 2026-05-01)

22 high-conviction predictions, all printed within 24h. Median TTP 6.0h. Source of truth: [`results_analysis.md`](results_analysis.md).

| Metric | Value |
|--------|-------|
| Print rate | **22/22 = 100%** |
| Median TTP | 6.0 hours |
| Avg \|predicted\| | 0.91% |
| Avg MFE | 3.13% |
| Avg MAE | -1.96% |
| Overshoot ratio | 3.5× |
| Most active asset | **POL (14 signals, 64%)** |
| 4hr direction (non-BTC) | 17/19 = 89.5% |
| -3% SL survival | 19/22 = 86.4% |
| **50/50 Scale-Out (no BTC), 19 trades** | **+784.0%** |
| **DCA -2% + ride overshoots, 19 trades** | **+3,618.2%** (Half A backtest) |
| **DCA -2% + TP at target, 19 trades** | **+1,315.5%** (Half B backtest) |
| Deployed strategy (live) | **50/50 split** (Half A rides, Half B TPs at target) — see [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) |

---

## ETH Two-Stage Model — How It Works

Three-file system (parallel A/B with the baseline):

| File | Purpose |
|------|---------|
| `eth_two_stage_4h_regime_high.json` | XGBoost regressor for high-volatility rows (`vol_24h > vol_split`) |
| `eth_two_stage_4h_regime_low.json` | XGBoost regressor for low-volatility rows (`vol_24h <= vol_split`) |
| `eth_two_stage_meta_4h.json` | Contains `threshold_vol_24h` (= 1.2487192132598723) |

**Inference logic:** compute `vol_24h` for current bar -> route to high/low model -> apply 0.682% signal threshold.

---

## ETH v2 Experiment — Status: NOT DEPLOYED

Holdout PF 1.354 (vs v1 1.140) but WF degraded to 3/6 FRAGILE. Root cause: ~3 months of OKX funding/OI history is noise for older WF windows. v1 baseline + two-stage remains the deployed pair.

**What's salvageable:**
- SHAP feature ranking (valid; use for conservative drops of 5-10 features, not 20)
- `features.py` bias check: **CLEAN** (validates ALL existing v1 results)
- Funding/OI infrastructure (revisit when 6+ months of history accumulate)

---

## Asset Score-Sheet — At a Glance

| Asset | 4hr threshold | Smoke PF (10t) | 200t holdout PF | WF | Verdict |
|-------|---------------|----------------|-----------------|----|---------|
| ETH | 0.682% | 1.80 | 1.140 | 6/6 ROBUST | **DEPLOYED** |
| SOL | 1.053% | 1.22 | **1.790** | 5/6 ROBUST | **DEPLOYED** |
| DOT | 0.918% | 1.43 | 1.619 (pseudohuber) / 1.295 (lowreg) | 6/6 ROBUST | **DEPLOYED (lowreg)** |
| POL | 0.941% | 1.28 | 1.213 (lowreg) / 1.315 (multiq) | 5/5 ROBUST (lowreg) | **DEPLOYED (lowreg)** |
| FIL | 0.842% | 1.635 | 0.988 | **5/6 ROBUST** at 200t | **READY** |
| SNX | 1.347% | 1.166 | **1.665** | **6/6 ROBUST** at 200t | **READY** |
| CHZ | 0.576% | 2.518 | **3.970** | **6/6 ROBUST** at 200t | **READY** |
| ZEC | 1.133% | 1.125 | **1.207** | **5/6 ROBUST** at 200t (4/6 → 5/6) | **READY** *(2026-05-09)* |
| MKR | — | 1.401 | 1.645 | 4/5 ROBUST at 20t -> **3/5 FRAGILE at 200t** | **SHELVED** |
| SAND | — | 1.110 | (not yet run) | 4/6 ROBUST at 20t | CANDIDATE |
| XTZ | — | 1.031 | (not yet run) | 4/6 ROBUST at 20t (marginal) | CANDIDATE |
| BTC | 0.12% | 1.19 | 1.303 | 2/6 FRAGILE | **LEGACY (dashboard only)** |

Full table with all 41 distinct coins: [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md).

---

## Key Insights Learned (decision log — won't go stale)

- **`q50_lowreg` wins walk-forward on every asset.** Never deploy another variant blindly. (Pseudohuber won DOT holdout but lowreg WF wins.)
- **4hr is the sweet spot for the 75-feature technical pipeline.** All longer timeframes failed.
- **Macro features failed for 1D predictions.** EDA inconclusive — see [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md).
- **Asymmetric payoff (high PF despite ~50% DA) is the signal pattern.** Coins need fat-tail moves, not directional accuracy.
- **200 trials can IMPROVE models OR overfit them.** FIL/SNX/CHZ/ZEC all improved (more data, stable structure). MKR degraded (truncated history at 2025-06-30, regime shift in 2023 H1). Rule of thumb: if 20t WF has any window with very few trades or a recent regime shift, the 200t pass is at risk of overfit. ZEC's 200t did expand its worst window from -3.9% to -22.6% — a softer version of the MKR overtrading pattern, but the other 5 windows compensated.
- **`features.py` is CLEAN** (no leakage; SHAP audit confirmed 2026-04-12).
- **Kraken USD pairs (not USDT)** — US geo-restrictions prevent Binance.
- **MATIC -> POL ticker rebrand** broke production silently — Kraken returns `EQuery:Invalid asset pair` rather than failing loudly. Always alert on stale prediction tables.

---

## Fee Decision (locked)

- Maker: 0.02% per leg -> **0.04% round-trip**
- Taker: 0.06% per leg -> 0.12% round-trip
- **Using `fee=0.04` (maker)** for all walk-forward and threshold computations.

---

## Roadmap — What's Next

### Immediate (this week)
1. Deploy **FIL**, **SNX**, **CHZ**, **ZEC** to VPS — see [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md). Each gets `predict_*.py`, `backfill_*.py`, `enrich_*.py`, Supabase migration, dashboard integration, cron entry.
2. Commit `vps-deploy.sh` PM2 fix (currently only on server, not in git).
3. Commit MATIC -> POL fix files (`predict_matic.py`, `backfill_matic_1hr_candles.py`, `enrich_matic_predictions.py`, `models/matic/config.json` — all changed on server, not pushed to git).
4. **Bot:** finish BYDFi adaptation (signal poller, order manager already done; need exchange-specific endpoints + auth pattern). Wire into CIL Cursor for prod systemd. See [`BOT_STATUS.md`](BOT_STATUS.md).

### Next priority
1. ~~**ZEC 200-trial**~~ — DONE 2026-05-09: PROMOTED TO READY.
2. **SAND 200-trial** (next 200t target — last meaningful candidate).
3. **XTZ 200-trial** (marginal — likely won't survive 200t scrutiny per the MKR pattern).
4. Monitor 4 deployed assets (ETH/SOL/DOT/POL) — continue high-conviction trading once bot is live.
5. ETH A/B verdict — which deployed model wins after 4+ weeks live? Drop the weaker one.

### Tier 1 — High impact (revisit when data ready)

| # | Improvement | Status | Notes |
|---|-------------|--------|-------|
| 1 | Funding rates + OI (with deep history) | Blocked — need 6+ months | OKX gave only ~3 months. Try CoinGlass ($30/mo) or Kaiko. |
| 2 | Conservative SHAP drops (5-10 features) | Ready to try | Less aggressive than v2's 20 drops |
| 3 | More training data (Kraken back to 2013) | Not started | Better generalization for BTC especially |

### Tier 2 / Tier 3 — see Improvement Roadmap inside this file (search "Model Improvement Roadmap" below) and also [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) for which coins to never re-test.

---

## SHAP Feature Importance (ETH q50_baseline, 2026-04-12)

**Top 5 features** (most important):
1. `close_to_ema_7` — price distance from 7-period EMA
2. `zscore_24` — 24-period z-score of close
3. `close_to_sma_24` — price distance from 24-period SMA
4. `stoch_k` — stochastic oscillator %K
5. `return_24h` — 24-hour return

**Bottom 5 features** (noise candidates): `return_2h`, `return_3h`, `return_4h` — near-zero SHAP importance.

Artifacts: `results/shap_eth_feature_ranking.csv`, `results/shap_eth_feature_importance.png`.

---

## MATIC -> POL Kraken Rebrand Incident (2026-04-15)

**What happened:** MATIC cron was active but no predictions were coming in. Kraken retired `MATICUSD` after Polygon's MATIC -> POL rebrand (late 2024). Every API call returned `EQuery:Invalid asset pair`.

**Fix (on VPS only — not committed to git yet):** defaults switched from `MATICUSD` to `POLUSD` in:
- `prediction_models/predict_matic.py` (`KRAKEN_PAIR` default + display string + docstring)
- `prediction_models/backfill_matic_1hr_candles.py` (`KRAKEN_PAIR` default + docstring)
- `prediction_models/enrich_matic_predictions.py` (`KRAKEN_PAIR` default)
- `prediction_models/models/matic/config.json` (`kraken_pair` field)

**Is the model still valid?** Yes. POL is the same token on the same chain — only the ticker changed. Price action, volume, and technical structure are continuous and identical.

**Action required:** commit and push the 4 file changes from `/var/www/crypto-innovate-labs` so the next git pull doesn't revert the pair.

---

## Security Note

**Rotate the Supabase service role key** — it was exposed in chat during deployment AND is visible in crontab. Regenerate in Supabase Dashboard -> Settings -> API, then update `/etc/environment` and crontab on VPS. Consider moving secrets out of crontab entirely.

---

## Why XGBoost Beat Deep Learning (BTC, 2026-03)

- **LSTM failed (PF 0.815):** ~6,000 rows too few for sequence models
- **Transformer okay (PF 1.032):** profitable but weaker direction accuracy
- **XGBoost won:** tree-based models excel with tabular features, sample-efficient
- **Note:** DL was only tested on BTC. ETH might show different results — not retested.

---

## Training Artifacts (key files)

| File | Purpose |
|------|---------|
| `models/xgb_q50_lowreg.json` | BTC model (LIVE on VPS) |
| `models/eth/eth_q50_baseline.json` + `eth_two_stage_4h_regime_{high,low}.json` + `eth_two_stage_meta_4h.json` | ETH A/B (LIVE on VPS) |
| `models/sol_q50_lowreg.json` | SOL (LIVE on VPS) |
| `models/dot_q50_lowreg.json` | DOT (LIVE on VPS) |
| `models/matic_q50_lowreg.json` | POL (LIVE on VPS) |
| `models/fil_q50_lowreg.json` | FIL (READY — not yet on VPS) |
| `models/snx_q50_lowreg.json` | SNX (READY) |
| `models/chz_q50_lowreg.json` | CHZ (READY) |
| `models/zec_q50_lowreg.json` | ZEC (READY *2026-05-09*) |
| `models/mkr_q50_lowreg.json` | MKR (SHELVED — kept for reference) |
| `results/walk_forward_FIL_4h_200t.{json,csv}` | FIL 200t WF (5/6 ROBUST) |
| `results/walk_forward_SNX_4h_200t.{json,csv}` | SNX 200t WF (6/6 ROBUST) |
| `results/walk_forward_CHZ_4h_200t.{json,csv}` | CHZ 200t WF (6/6 ROBUST) |
| `results/walk_forward_ZEC_4h_200t.{json,csv}` | ZEC 200t WF (5/6 ROBUST, avg PF 1.384) |
| `results/walk_forward_MKR_4h_200t.{json,csv}` | MKR 200t WF (3/5 FRAGILE — SHELVED) |
| `results/high_conviction_FIL_4h_q50_lowreg.json` | FIL 90th-pct \|pred\| = 0.842% |
| `results/high_conviction_SNX_4h_q50_lowreg.json` | SNX 90th-pct \|pred\| = 1.347% |
| `results/high_conviction_CHZ_4h_q50_lowreg.json` | CHZ 90th-pct \|pred\| = 0.576% |
| `results/high_conviction_ZEC_4h_q50_lowreg.json` | (pending — generate at deploy time) |
| `results/walk_forward_{SAND,XTZ}_4h.{json,csv}` | 20t WF screening for the remaining two candidates |
| `results/walk_forward_ZEC_4h_20t.{json,csv}` | ZEC 20t baseline (preserved for comparison) |
| `results/xgb_smoke_*_4h.json` | All 30+ smoke test results (full inventory in [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md)) |

---

## Supabase Migrations

| Migration | Tables | Status |
|-----------|--------|--------|
| (initial) | `btc_predictions`, `btc_candles_1hr` | Applied |
| (ETH) | `eth_predictions`, `eth_candles_1hr` | Applied |
| 027+ | `sol_predictions`, `sol_candles_1hr`, `dot_predictions`, `dot_candles_1hr` | Applied (updated schema: `time_unix`, `volume`, `trades_count`) |
| 030 | `matic_predictions`, `matic_candles_1hr` | Applied (2026-04-15) |
| **PLANNED 031-034** | `fil_*`, `snx_*`, `chz_*`, `zec_*` | Pending — see [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) |

---

## Related Docs

- [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) — Every coin tested, with PF / DA / verdict / why-it-failed
- [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — Full strategy comparison, 50/50 split, BYDFi notes
- [`results_analysis.md`](results_analysis.md) — 22-trade MAE/MFE/TTP raw data
- [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) — How to deploy FIL/SNX/CHZ/ZEC this week
- [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) — How the strategy evolved v1 -> v5
- [`BOT_STATUS.md`](BOT_STATUS.md) — Bot MVP state, BYDFi migration
- [`SERVER_RESOURCE_NEEDS.md`](SERVER_RESOURCE_NEEDS.md) — VPS + Supabase capacity for 8 pipelines
- [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md) — 1D macro R&D
- [`TRAINING_PLAN.md`](TRAINING_PLAN.md) — Historical (BTC training plan, mostly archived)

- **2026-05-09 11:51** — Smoke batch 1 complete: 10 tested, 0 errors, 8 signals (1INCH, ACA, ACH, ADX, AGLD, AIR, ALCX, ALGO). Running total tested: 10 new coins this session.

- **2026-05-09 11:56** — Smoke batch 2 complete: 10 tested, 0 errors, 5 signals (ALICE, ALPHA, ANKR, APE, APU). Running total tested: 20 new coins this session.

- **2026-05-09 12:02** — Smoke batch 3 complete: 10 tested, 0 errors, 3 signals (ASTR, ATLAS, BADGER). Running total tested: 30 new coins this session.

- **2026-05-09 12:08** — Smoke batch 4 complete: 10 tested, 0 errors, 3 signals (BCH, BICO, BIT). Running total tested: 40 new coins this session.

- **2026-05-09 12:14** — Smoke batch 5 complete: 10 tested, 0 errors, 8 signals (BNC, BOBA, BODEN, BONK, BRICK, BSX, BTT, C98). Running total tested: 50 new coins this session.

- **2026-05-09 12:20** — Smoke batch 6 complete: 10 tested, 0 errors, 7 signals (CELR, CFG, CHR, CLOUD, CQT, CSM, CTSI). Running total tested: 60 new coins this session.

- **2026-05-09 12:25** — Smoke batch 7 complete: 10 tested, 0 errors, 5 signals (CVC, CVX, DASH, DENT, DYDX). Running total tested: 70 new coins this session.

- **2026-05-09 12:31** — Smoke batch 8 complete: 10 tested, 0 errors, 6 signals (ENS, EOS, ETHW, EUL, EWT, FARM). Running total tested: 80 new coins this session.

- **2026-05-09 12:37** — Smoke batch 9 complete: 10 tested, 0 errors, 6 signals (FIDA, FIS, FLOKI, FLOW, FORTH, FWOG). Running total tested: 90 new coins this session.

- **2026-05-09 12:43** — Smoke batch 10 complete: 10 tested, 0 errors, 5 signals (FXS, GALA, GAL, GARI, GMT). Running total tested: 100 new coins this session.

- **2026-05-09 12:48** — Smoke batch 11 complete: 10 tested, 0 errors, 7 signals (GNO, GST, GTC, GUN, HDX, HNT, HONEY). Running total tested: 110 new coins this session.

- **2026-05-09 12:54** — Smoke batch 12 complete: 10 tested, 0 errors, 8 signals (ICX, IDEX, INTR, JASMY, JTO, JUNO, JUP, KAR). Running total tested: 120 new coins this session.

- **2026-05-09 12:59** — Smoke batch 13 complete: 10 tested, 0 errors, 9 signals (KEEP, KERNEL, KEY, KILT, KINT, KIN, KNC, KP3R, KSM). Running total tested: 130 new coins this session.

- **2026-05-09 13:07** — Smoke batch 14 complete: 10 tested, 0 errors, 7 signals (L3, LCX, LMWR, LPT, LRC, LUNA2, LUNA). Running total tested: 140 new coins this session.

- **2026-05-09 13:12** — Smoke batch 15 complete: 10 tested, 0 errors, 6 signals (MC, MEW, MIR, MLN, MNGO, MNT). Running total tested: 150 new coins this session.

- **2026-05-09 13:18** — Smoke batch 16 complete: 10 tested, 0 errors, 9 signals (MOON, MORPHO, MOVR, MULTI, MV, MXC, NANO, NMR, NODL). Running total tested: 160 new coins this session.

- **2026-05-09 13:23** — Smoke batch 17 complete: 10 tested, 0 errors, 6 signals (NOS, NYM, OCEAN, OMG, ORCA, OXY). Running total tested: 170 new coins this session.

- **2026-05-09 13:28** — Smoke batch 18 complete: 10 tested, 0 errors, 6 signals (PEPE, PHA, POLIS, POLS, POND, POPCAT). Running total tested: 180 new coins this session.

- **2026-05-09 13:33** — Smoke batch 19 complete: 10 tested, 0 errors, 7 signals (POWR, PRCL, PRIME, PROMPT, PSTAKE, QTUM, RAD). Running total tested: 190 new coins this session.

- **2026-05-09 13:40** — Smoke batch 20 complete: 10 tested, 0 errors, 6 signals (RARE, RARI, RBC, REN, REP, REPV2). Running total tested: 200 new coins this session.

- **2026-05-09 13:45** — Smoke batch 21 complete: 10 tested, 0 errors, 8 signals (ROOK, RPL, RSR, SAGA, SAMO, SBR, SCRT, SC). Running total tested: 210 new coins this session.

- **2026-05-09 13:51** — Smoke batch 22 complete: 10 tested, 0 errors, 8 signals (SDN, SGB, SKY, SPELL, STEP, STG, STORJ, STRD). Running total tested: 220 new coins this session.

- **2026-05-09 13:56** — Smoke batch 23 complete: 10 tested, 0 errors, 5 signals (STRK, SUN, SUPER, SUSHI, TEER). Running total tested: 230 new coins this session.

- **2026-05-09 14:00** — Smoke batch 24 complete: 10 tested, 0 errors, 5 signals (TLM, TOKE, TON, TRAC, TREMP). Running total tested: 240 new coins this session.

- **2026-05-09 14:05** — Smoke batch 25 complete: 10 tested, 0 errors, 5 signals (T, TVK, UMA, UNFI, WAVES). Running total tested: 250 new coins this session.

- **2026-05-09 14:11** — Smoke batch 26 complete: 10 tested, 0 errors, 5 signals (WOO, XCN, XRPRL, XRT, YFI). Running total tested: 260 new coins this session.

- **2026-05-09 14:13** — Smoke batch 27 complete: 4 tested, 0 errors, 2 signals (ZEUS, ZRX). Running total tested: 264 new coins this session.
