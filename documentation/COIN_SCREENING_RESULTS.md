# Coin Screening Results — Master Reference (41 distinct coins)

> **Doc refresh:** 2026-05-08 (initial) · **2026-05-09 (ZEC 200t added)** · **Purpose:** Single, exhaustive lookup for every coin we've ever tested at the 4hr horizon. Sorted by verdict so you can immediately see what's deployed, what's ready, what's shelved, and what to never re-test. Use this as the "do not retry" memo.
> **Numbers are grounded** in the actual `results/xgb_smoke_*_4h.json` and `results/walk_forward_*_4h*.json` files at the time of refresh.
> **Related docs:** [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) · [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md)

---

## Verdict Legend

| Badge | Meaning |
|-------|---------|
| **DEPLOYED** | Live in production on VPS; signals being traded (or BTC: dashboard-only) |
| **READY** | Passed 200-trial walk-forward; queued for deployment |
| **CANDIDATE** | Passed 20-trial WF screening (4/6+ ROBUST); 200-trial pending |
| **SHELVED** | Failed 200-trial WF or never deployable; do not retry without changing the recipe |
| **FAILED** | Smoke test PF < 1.0 (or PF > 1.0 but failed signal-quality gate); no signal |
| **LEGACY** | Was deployed at some point; superseded or deprecated for trading |

---

## Quick Roster (49 coins — updated 2026-05-10)

| Status | Count | Coins |
|--------|-------|-------|
| **DEPLOYED (traded)** | 4 | ETH, SOL, DOT, POL |
| **DEPLOYED (legacy / dashboard)** | 1 | BTC |
| **READY** | 7 | FIL, SNX, CHZ, ZEC, EOS, FLOW, KNC |
| **CANDIDATE (200t WF done)** | 3 | SAND, XTZ, 1INCH |
| **SHELVED at 200t** | 2 | MKR, ALGO |
| **SHELVED at WF (FRAGILE/FRAGILE)** | 8 | ADA, LINK, TIA, DASH, PEPE, FXS + ALGO WF skipped |
| **FAILED smoke (original batches)** | 26 | AAVE, ARB, ATOM, AVAX, COMP, CRV, DOGE, ENJ, FET, GRT, IMX, INJ, KAVA, LTC, MANA, MELANIA, NEAR, OP, PENDLE, RENDER, SEI, SHIB, STX, SUI, UNI, XRP |
| **DISTINCT TOTAL** | **49** | 41 legacy + 8 from viable-8 batch (2026-05-10) |

---

## Tier 1 — DEPLOYED (live trading, 4)

Each row = one model running on the VPS, contributing high-conviction signals to live trading on BYDFi via the bot (when bot goes live).

| Asset | 4hr bars | Threshold | Smoke PF (10t) | 200t holdout PF | WF (200t/20t) | Sector | Live since | Why it succeeded |
|-------|----------|-----------|----------------|-----------------|---------------|--------|-----------|------------------|
| **ETH** | 3,427 | 0.682% | 1.797 | 1.140 (baseline) | **6/6 ROBUST** avg **1.775** PnL +12.0% | L1 (Ethereum) | 2026-04-12 | Most robust large-cap; A/B with two-stage variant; 5/7 experiments profitable |
| **SOL** | 9,942 | 1.053% | 1.22 | **1.790** | **5/6 ROBUST** avg **2.141** PnL +16.0% | L1 (Solana) | 2026-04-15 | Highest holdout PF AND highest avg WF PF in program; selective trader (2.4% trade rate) |
| **DOT** | 11,765 | 0.918% | 1.43 | 1.295 (lowreg) / 1.619 (pseudohuber, not deployed) | **6/6 ROBUST** avg **1.414** PnL +17.6% | L1 (Polkadot) | 2026-04-15 | 6/7 experiments profitable (best ratio); pseudohuber won holdout but lowreg won WF — deploy WF winner |
| **POL** | 8,485 | 0.941% | 1.28 | 1.213 (lowreg) / 1.315 (multiq) | **5/5 ROBUST** avg **1.253** PnL +14.3% (W6 has no test data) | L2 (Polygon) | 2026-04-15 | Only L2 to pass; high signal frequency (15.5% trade rate); MATIC -> POL ticker rebrand handled |

---

## Tier 1 — DEPLOYED (legacy, dashboard-only, 1)

| Asset | 4hr bars | Threshold | Smoke PF | 200t holdout PF | WF | Sector | Status | Why deprecated for trading |
|-------|----------|-----------|----------|-----------------|----|---------|--------|--------------------------|
| **BTC** | 1,701 | 0.12% | 1.19 | 1.303 | **2/6 FRAGILE** avg 0.984 PnL -19.1% | L1 (Bitcoin) | LEGACY (dashboard only since 2026-04-20) | 0/3 high-conviction direction in live trading; threshold 0.12% too tight to clear 0.04% round-trip fee meaningfully; FRAGILE WF (only 2 of 6 windows profitable, lost -62.5% in 2023 H1) |

---

## Tier 2 — READY TO DEPLOY (4)

These passed 200-trial WF and are queued for VPS deployment this week. See [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md).

| Asset | 4hr bars | Threshold | Smoke PF | 200t holdout PF | WF (200t) | Worst window | Sector | Why it qualified |
|-------|----------|-----------|----------|-----------------|-----------|--------------|--------|-----------------|
| **FIL** | (~10K) | **0.842%** | **1.635** (+83% PnL) | 0.988 | **5/6 ROBUST** avg **1.550** PnL **+27.5%** | PF 0.727, PnL **-15.77%** | Storage | 200t IMPROVED over 20t (avg 1.363 -> 1.550). Worst window painful but 5 of 6 strongly profitable; storage sector uncorrelated to L1/L2 basket |
| **SNX** | 11,582 | **1.347%** | **1.166** (+77% PnL, 405 trades) | **1.665** (242 trades, +138% PnL) | **6/6 ROBUST** avg **1.452** PnL **+33.0%** | PF 1.039, PnL **+4.08%** | DeFi (Synthetix synthetics) | **Best WF in program** — zero losing windows. The worst window is still positive (+4%). Threshold 1.347% means very selective signals |
| **CHZ** | 9,774 | **0.576%** | **2.518** (+41% PnL, 56 trades) | **3.970** (37 trades, +29% PnL) | **6/6 ROBUST** avg **1.291** PnL +16.1% | PF 1.048, PnL **+2.08%** | Sports / fan tokens | Highest holdout PF in program; uncorrelated to crypto sector basket; very selective (1.95% trade rate); low threshold 0.576% means more frequent signals than SNX |
| **ZEC** | **20,062** | **1.133%** | **1.125** (+60% PnL, 339 trades, 10t) | **1.207** (517 trades, +134% PnL) | **5/6 ROBUST (200t)** avg **1.384** PnL +4.2% | PF 0.787, PnL **-22.63%** (W3 2024 H1, 141 over-traded bars) | Privacy | 200t IMPROVED over 20t (4/6 -> 5/6 ROBUST, avg PF 1.328 -> 1.384). 200t holdout PF doubled the smoke result and PnL +134% vs +60%. Largest data depth in program (20K bars). Worst window is meaningful but not MKR-cliff — the other 5 windows are all 1.05+ PF. Privacy sector uncorrelated to current 8-model basket |

---

## Tier 3 — CANDIDATES (4/6 ROBUST at 20t, 200t pending) (2)

| Asset | 4hr bars | Smoke PF | Smoke trades | WF (20t) | WF avg PnL | Worst window | Sector | Notes |
|-------|----------|----------|--------------|----------|------------|--------------|--------|-------|
| **SAND** | 10,100 | 1.110 (+13% PnL) | 135 | **4/6 ROBUST** avg **1.153** | +6.37% | PF 0.851, -17.56% | Metaverse | Marginal — worst window meaningfully negative. **Next 200t target now that ZEC promoted.** |
| **XTZ** | 15,784 | 1.031 (+6% PnL) | 161 | **4/6 ROBUST** avg **1.051** | +4.37% | PF 0.687, -12.51% | L1 (Tezos) | **Highest 200t-overfit risk** — smoke barely above 1.0, similar profile to MKR which degraded at 200t. Lowest priority |

---

## Tier 4 — SHELVED at 200t (1)

| Asset | 4hr bars | Smoke PF | 200t holdout | WF 20t | WF 200t (DEGRADED) | Sector | Why shelved |
|-------|----------|----------|--------------|--------|---------------------|--------|-------------|
| **MKR** | 8,931 | 1.401 (+58% PnL, 153 trades) | 1.645 | **4/5 ROBUST** avg 1.273 PnL +15.7% | **3/5 FRAGILE** avg **1.178** PnL **-1.63%**, worst PF **0.661** worst PnL **-54.83%** | DeFi (Maker / lending) | 200-trial Optuna over-fit aggressive trading. Window 1 went from PF 1.227 (70 trades) to PF 0.661 (**224 trades, -54.83% PnL**) — classic over-aggressive trading. Window 6 unevaluable (data ends 2025-06-30). **Don't retry without smaller-capacity model** (lower `max_depth`, fewer trees) — the data and structure can support a model, just not at 200 Optuna trials with default hyperparameter ranges |

---

## Tier 5 — SHELVED at WF (smoke YES, WF FRAGILE) (3)

| Asset | 4hr bars | Smoke PF | WF | Avg WF PnL | Worst window | Sector | Why shelved |
|-------|----------|----------|----|------------|--------------|--------|-------------|
| **ADA** | 15,906 | 1.23 | **3/6 FRAGILE** avg 1.037 | +0.08% | PF 0.661, -8.68% | L1 (Cardano) | Smoke had signal but WF inconsistent across regimes. ADA is technically-noisy at 4hr — pattern doesn't generalize across the full history |
| **LINK** | ~8,000 | **10.35** *(only 11 trades — statistical noise)* | **3/6 FRAGILE** avg 1.300 | +2.10% | PF 0.714, -12.54% | Oracle | The high smoke PF was 11-trade noise, not signal. WF correctly exposed it as fragile |
| **TIA** | 4,752 | 1.000 (+0.07% PnL, 199 trades — marginal) | **WF FAILED** (data range error) | — | — | Modular DA layer | Only ~4,750 4h bars starting 2023-10-31. The standard 6-window WF needs pre-2023-H1 history, which TIA doesn't have. Smoke (PF 1.0) doesn't justify a custom shorter-history WF |

---

## Tier 6 — FAILED smoke / no signal (26)

These coins were tested but failed the smoke-test gate (`PF > 1.0 AND (DA > 52% OR PnL > +20%)`). **Don't retry unless `features.py` meaningfully changes.** Sorted by smoke PF descending.

| Asset | 4hr bars | Threshold | Smoke PF | Smoke DA | Smoke PnL | Smoke trades | Sector | One-line why |
|-------|----------|-----------|----------|----------|-----------|--------------|--------|-------------|
| **PENDLE** | 3,439 | 1.391% | 1.050 | 46.88% | +4.15% | 128 | DeFi yield | PF > 1 but DA < 52% AND PnL < +20% — failed signal-quality gate |
| **XRP** | 18,872 | 0.809% | 1.028 | (37% trade rate) | (positive) | 1,390 | Payments | PF nominally > 1 but 37% trade rate = noise / over-trading, not real signal |
| **IMX** | 8,422 | 1.204% | 0.986 | 53.49% | -1.98% | 129 | L2 (gaming) | Edge of breakeven, no profit |
| **SHIB** | 8,952 | 0.84% | 0.984 | — | — | — | Memecoin | No signal |
| **AVAX** | ~1,700 | 0.95% | 0.955 | — | — | — | L1 | No signal |
| **KAVA** | 11,968 | 1.173% | 0.944 | 49.56% | -6.16% | 113 | L1 (DeFi) | No signal |
| **DOGE** | 13,104 | 0.86% | 0.978 | — | — | — | Memecoin | No signal |
| **SUI** | 5,829 | 1.240% | 0.913 | 48.63% | -12.29% | 183 | L1 | No signal |
| **GRT** | 11,032 | 1.198% | 0.903 | 51.06% | -9.22% | 94 | Indexing | No signal |
| **CRV** | 11,582 | 1.280% | 0.898 | 66.67% | -1.54% | 6 | DeFi (DEX) | Only 6 trades (high threshold filtered out everything) — not a real result |
| **LTC** | ~3,400 | 0.81% | 0.875 | — | — | — | Bitcoin fork | Smoke gate failed. (A `walk_forward_LTC_4h.json` exists from early multi-asset run showing 5/6 with arithmetic-blown avg PF from one near-zero-loss fold, worst PF 0.798 — but the smoke gate is the deploy filter, so LTC stays shelved.) |
| **INJ** | 9,585 | 1.316% | 0.871 | 46.72% | -17.00% | 122 | L1 (DeFi) | No signal |
| **STX** | 6,994 | 1.150% | 0.865 | 53.03% | -6.96% | 66 | Bitcoin layer | No signal |
| **COMP** | 11,941 | 1.180% | 0.853 | 50.00% | -14.41% | 96 | DeFi (lending) | No signal |
| **MANA** | 11,052 | 1.034% | 0.830 | 54.35% | -24.38% | 138 | Metaverse | No signal — DA decent but big PnL drawdown |
| **UNI** | 11,418 | 1.071% | 0.827 | — | — | — | DeFi (DEX) | No signal |
| **ATOM** | 14,657 | 1.101% | 0.774 | — | — | — | L1 (Cosmos) | No signal |
| **NEAR** | 7,764 | 1.001% | 0.767 | — | — | — | L1 | No signal |
| **ENJ** | 10,087 | 1.087% | 0.874 | 51.06% | -13.34% | 94 | Gaming | No signal |
| **RENDER** | 3,075 | 1.249% | 0.553 | 47.57% | -53.90% | 103 | Compute network | No signal — actively destroyed capital |
| **MELANIA** | 2,073 | 1.14% | 0.530 | — | — | — | Memecoin | No signal — too short a price history |
| **SEI** | 5,212 | 1.306% | 0.234 | 28.57% | -5.21% | 7 | L1 | **Worst smoke result in program** — 7 trades, 28% DA |
| **AAVE** | 11,052 | 1.122% | (no signal — old script) | — | — | — | DeFi (lending) | Bible: NO SIGNAL |
| **ARB** | 6,084 | 0.962% | (no signal — old script) | — | — | — | L2 (Arbitrum) | Bible: NO SIGNAL |
| **FET** | 7,981 | 1.310% | (no signal — old script) | — | — | — | AI | Bible: NO SIGNAL |
| **OP** | 4,945 | 1.178% | (no signal — old script) | — | — | — | L2 (Optimism) | Bible: NO SIGNAL |

> **Note on the "old script" rows (AAVE, ARB, FET, OP):** these were tested with `kraken_smoke_new5_batch.py` which used a JSON output format that doesn't populate `evaluation_q50_lowreg`. The bible's `LOCAL_TRAINING_STATUS.md` step 51 records them as NO SIGNAL. The bare smoke JSONs are still in `results/xgb_smoke_{AAVE,ARB,FET,OP}_4h.json` for audit.

---

## Patterns Observed Across the 41-Coin Sweep

### Where signal lives

| Cluster | Verdict count | What worked |
|---------|---------------|-------------|
| Large L1s | 4/4 (BTC*, ETH, SOL, DOT) | Mature liquidity + structured price action. *BTC's threshold is too tight for live trading, hence the deprecation — but it still passes smoke and 200t holdout |
| Large L2 | 1/4 (POL only; ARB, OP, IMX failed) | POL is the exception — Polygon's price action is uniquely structured among L2s |
| DeFi infrastructure | 1/9 (SNX only; AAVE, COMP, CRV, GRT, INJ, KAVA, MKR-shelved, UNI failed) | Synthetic-asset DEXes (SNX) > lending (AAVE, COMP, MKR shelved) > general DEXes (CRV, UNI). MKR was the closest call — passed smoke + 20t WF, failed 200t. |
| Sector-uncorrelated tokens | 1/2 (CHZ wins; MELANIA fails) | CHZ (sports/fan tokens) trades on different fundamentals than the crypto basket — that uncorrelation shows up as cleaner technical structure |
| Storage | 1/1 (FIL) | Only one tested — clean win |
| Privacy | 1/1 (ZEC, candidate) | Only one tested — strong smoke + 4/6 WF |
| Memecoins | 0/4 (SHIB, DOGE, MELANIA, plus FET if you classify it as memecoin-adjacent) | Pure narrative price action, no technical structure |
| L1 newcomers | 0/6 (TIA shelved, INJ, KAVA, NEAR, SEI, SUI failed) | Insufficient data depth + immature liquidity |
| Modular / chains | 1/2 (TIA shelved, STX failed) | TIA passed smoke marginally, but data history too short |

### What 200t did to candidates

| Asset | 20t WF | 200t WF | Outcome |
|-------|--------|---------|---------|
| **FIL** | 4/6 ROBUST avg PF 1.363 | **5/6 ROBUST avg PF 1.550** | IMPROVED → DEPLOY |
| **SNX** | 5/6 ROBUST avg PF 1.442 | **6/6 ROBUST avg PF 1.452** | IMPROVED + perfect window count → DEPLOY |
| **CHZ** | 5/6 ROBUST avg PF 1.470 | **6/6 ROBUST avg PF 1.291** | Window count improved, avg PF slightly down — still 6/6 → DEPLOY |
| **ZEC** | 4/6 ROBUST avg PF 1.328 | **5/6 ROBUST avg PF 1.384** | IMPROVED window count + slight avg-PF lift → DEPLOY (worst window degraded, but no MKR-cliff) |
| **MKR** | 4/5 ROBUST avg PF 1.273 | 3/5 FRAGILE avg PF 1.178 | DEGRADED + window count dropped → SHELVE |

**Pattern:** 200t works when the underlying signal is strong and the data has stable structure across 6 windows. It overfits when (a) data is truncated mid-2025 (MKR), (b) early windows have a regime that doesn't resemble recent data (MKR Window 1: 224 trades and -54.83% PnL at 200t vs 70 trades and +22.7% PnL at 20t).

**ZEC sub-pattern:** Trade count expanded under 200t (60→517 in holdout, modestly higher per window in WF). Worst window (W3 2024 H1) jumped from 16 trades / -3.9% to 141 trades / -22.6% — a mild version of MKR's overtrading. The other 5 windows compensate, so it stays ROBUST. **Watch live: if ZEC enters 100+ trades in a real-world window, that's the 2024 H1 risk repeating.**

### What separated DEPLOYED from CANDIDATE from SHELVED

| Layer | DEPLOYED (4) + READY (4) | CANDIDATE (2) | SHELVED (4) |
|-------|--------------------------|---------------|-------------|
| Smoke PF | >= 1.13 (median 1.40; ZEC lowest at 1.13) | 1.03 - 1.11 | varies |
| WF count ROBUST | >= 5/6 at 200t (or 5/5) | 4/6 at 20t | <= 3/6 at WF |
| Worst window PF | >= 0.727 (FIL was the lowest until ZEC's 0.787) | >= 0.687 | <= 0.687 |
| Worst window PnL | >= -22.63% (ZEC W3 outlier; FIL at -15.77%) | <= -17.56% (SAND) | <= -54.83% (MKR Window 1 at 200t) |

**Heuristic for future screening:** if smoke PF is < 1.15 OR worst-window PF < 0.75 in 20t WF, the asset is probably going to fall apart at 200t. Save the GPU time.

---

## Sector Diversification Score (deployed + ready, 8 models)

| Sector | Models | Notes |
|--------|--------|-------|
| L1 (Bitcoin) | BTC | legacy / dashboard only |
| L1 (Ethereum) | ETH | deployed |
| L1 (Solana) | SOL | deployed |
| L1 (Polkadot) | DOT | deployed |
| L2 (Polygon) | POL | deployed |
| Storage | FIL | ready |
| DeFi (Synthetics) | SNX | ready |
| Sports / fan tokens | CHZ | ready |
| Privacy | ZEC | ready |

**8 active sectors after FIL/SNX/CHZ/ZEC deploy** — no two tradeable assets are correlated to the same primary narrative. POL doesn't share L2 exposure with anything, FIL doesn't share storage exposure with anything, SNX doesn't share synthetics exposure with anything, CHZ doesn't share sports/entertainment exposure with anything, ZEC doesn't share privacy exposure with anything. This diversification is intentional and is the reason we screen by signal first and sector exposure second.

---

## Files Cited

| Result file | Asset | Purpose |
|-------------|-------|---------|
| `results/xgb_smoke_{ASSET}_4h.json` | each | Smoke metrics |
| `results/xgb_experiments_{ASSET}_4h.json` | ETH, SOL, DOT, MATIC | Full 7-experiment 200t comparison |
| `results/walk_forward_{ASSET}_4h.json` | each (no `_200t` suffix means 20t) | Walk-forward results |
| `results/walk_forward_{FIL,SNX,CHZ,ZEC,MKR}_4h_200t.json` | promoted candidates | 200-trial WF |
| `results/walk_forward_{FIL,SNX,CHZ,ZEC,MKR}_4h_20t.json` | same | Preserved 20-trial baseline |
| `results/high_conviction_{FIL,SNX,CHZ}_4h_q50_lowreg.json` | each | 90th-percentile threshold (ZEC pending — generate at deploy time) |

---

## Related Docs

- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — overall project state and timeline
- [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) — deploy FIL/SNX/CHZ
- [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — how high-conviction signals are traded
- [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) — how the strategy evolved
- [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md) — separate workstream for 1D+ predictions


---

## Batch 1 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **1INCH** | 9,582 | 1.010% | 1.364 | 53.2% | +46.7% | 158 | DeFi DEX aggregator | Batch 1 | Signal present — needs WF |
| **ACA** | 7,879 | 1.724% | 3.756 | 70.6% | +474.1% | 211 | Polkadot DeFi | Batch 1 | Signal present — needs WF |
| **ACH** | 7,757 | 1.199% | 1.066 | 60.0% | +2.0% | 20 | Payments | Batch 1 | Signal present — needs WF |
| **ADX** | 5,881 | 1.364% | 2.713 | 64.6% | +244.1% | 178 | Ad network | Batch 1 | Signal present — needs WF |
| **AEVO** | 3,393 | 1.406% | nan | nan% | +0.0% | 0 | Options DEX | Batch 1 | No signal |
| **AGLD** | 5,021 | 1.700% | 2.168 | 71.4% | +12.6% | 7 | Gaming | Batch 1 | Signal present — needs WF |
| **AIR** | 8,171 | 1.776% | 2.468 | 67.3% | +239.9% | 147 | Infrastructure | Batch 1 | Signal present — needs WF |
| **AKT** | 8,483 | 1.072% | 0.652 | 41.7% | -16.5% | 48 | Decentralized cloud | Batch 1 | No signal |
| **ALCX** | 7,507 | 1.224% | 1.158 | 50.3% | +47.9% | 288 | DeFi lending | Batch 1 | Signal present — needs WF |
| **ALGO** | 13,015 | 1.101% | 1.361 | 57.2% | +105.1% | 271 | L1 (Algorand) | Batch 1 | Signal present — needs WF |

**Signals this batch (8):** 1INCH, ACA, ACH, ADX, AGLD, AIR, ALCX, ALGO


---

## Batch 2 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **ALICE** | 6,112 | 1.556% | 2.089 | 58.5% | +159.9% | 123 | Gaming NFT | Batch 2 | Signal present — needs WF |
| **ALPHA** | 6,437 | 1.363% | 1.158 | 51.9% | +31.9% | 185 | DeFi yield | Batch 2 | Signal present — needs WF |
| **ALT** | 3,264 | 1.481% | 0.816 | 72.7% | -5.5% | 11 | L2 (AltLayer) | Batch 2 | No signal |
| **ANKR** | 9,996 | 1.058% | 1.522 | 56.9% | +18.7% | 51 | Web3 infra | Batch 2 | Signal present — needs WF |
| **ANT** | 7,770 | 1.340% | 0.000 | 0.0% | -1.1% | 2 | Governance/DAO | Batch 2 | No signal |
| **APE** | 8,308 | 1.082% | 1.524 | 64.7% | +17.3% | 34 | NFT/Gaming | Batch 2 | Signal present — needs WF |
| **API3** | 7,668 | 1.207% | 1.144 | 49.1% | +11.1% | 53 | Oracle | Batch 2 | No signal |
| **APT** | 7,006 | 1.021% | 0.982 | 53.3% | -3.6% | 240 | L1 (Aptos) | Batch 2 | No signal |
| **APU** | 2,486 | 1.968% | 6.904 | 78.6% | +21.8% | 14 | Memecoin | Batch 2 | Signal present — needs WF |
| **ARKM** | 3,458 | 1.434% | 0.679 | 43.8% | -7.8% | 16 | Intelligence platform | Batch 2 | No signal |

**Signals this batch (5):** ALICE, ALPHA, ANKR, APE, APU


---

## Batch 3 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **ARPA** | 6,544 | 1.151% | 0.837 | 47.4% | -27.6% | 156 | Privacy/compute | Batch 3 | No signal |
| **AR** | 1,623 | 1.215% | 1.618 | 50.0% | +0.2% | 2 | Permaweb storage | Batch 3 | No signal |
| **ASTR** | 8,617 | 1.140% | 1.178 | 54.5% | +25.1% | 200 | L1 (Astar) | Batch 3 | Signal present — needs WF |
| **ATH** | 2,486 | 1.203% | 0.651 | 45.5% | -31.9% | 77 | DeFi | Batch 3 | No signal |
| **ATLAS** | 8,392 | 1.389% | 3.243 | 69.5% | +63.2% | 59 | Gaming (Star Atlas) | Batch 3 | Signal present — needs WF |
| **AUDIO** | 7,631 | 1.316% | 1.149 | 49.3% | +17.5% | 144 | Music streaming | Batch 3 | No signal |
| **AXS** | 9,775 | 1.000% | 0.890 | 47.8% | -20.1% | 228 | Gaming (Axie) | Batch 3 | No signal |
| **BABY** | 1,686 | 1.213% | 0.726 | 47.4% | -8.5% | 57 | Meme/L1 | Batch 3 | No signal |
| **BADGER** | 8,491 | 1.271% | 1.380 | 48.2% | +83.4% | 278 | BTC DeFi | Batch 3 | Signal present — needs WF |
| **BAL** | 10,785 | 1.189% | 0.999 | 54.9% | -0.1% | 133 | DeFi DEX (Balancer) | Batch 3 | No signal |

**Signals this batch (3):** ASTR, ATLAS, BADGER


---

## Batch 4 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **BAND** | 9,088 | 1.177% | 0.793 | 48.5% | -59.6% | 303 | Oracle | Batch 4 | No signal |
| **BAT** | 13,875 | 1.042% | 0.870 | 52.1% | -34.5% | 213 | Browser ad token | Batch 4 | No signal |
| **BCH** | 18,421 | 0.887% | 1.311 | 51.4% | +20.6% | 70 | Bitcoin fork | Batch 4 | Signal present — needs WF |
| **BEAM** | 3,775 | 1.431% | 0.947 | 48.4% | -6.5% | 155 | Gaming/privacy | Batch 4 | No signal |
| **BICO** | 7,503 | 1.367% | 1.366 | 54.2% | +38.4% | 96 | Web3 middleware | Batch 4 | Signal present — needs WF |
| **BIGTIME** | 3,089 | 1.527% | 0.579 | 38.5% | -6.4% | 13 | Gaming NFT | Batch 4 | No signal |
| **BIT** | 6,782 | 1.632% | 2.163 | 64.3% | +267.8% | 238 | Exchange token | Batch 4 | Signal present — needs WF |
| **BLUR** | 6,252 | 1.232% | 0.612 | 37.1% | -17.5% | 35 | NFT marketplace | Batch 4 | No signal |
| **BLZ** | 7,071 | 1.137% | 0.864 | 45.0% | -10.1% | 40 | Decentralized storage | Batch 4 | No signal |
| **BNB** | 1,659 | 0.536% | 0.467 | 53.6% | -8.0% | 28 | Exchange token (BSC) | Batch 4 | No signal |

**Signals this batch (3):** BCH, BICO, BIT


---

## Batch 5 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **BNC** | 8,408 | 1.609% | 7.186 | 64.9% | +672.9% | 316 | Liquid staking | Batch 5 | Signal present — needs WF |
| **BNT** | 8,391 | 1.093% | 0.820 | 44.8% | -14.8% | 96 | DeFi DEX (Bancor) | Batch 5 | No signal |
| **BOBA** | 6,439 | 1.105% | 1.117 | 56.1% | +14.1% | 139 | L2 | Batch 5 | Signal present — needs WF |
| **BODEN** | 3,340 | 2.273% | 1.324 | 52.9% | +89.7% | 225 | Memecoin (political) | Batch 5 | Signal present — needs WF |
| **BOND** | 7,591 | 1.342% | 0.797 | 58.9% | -40.9% | 73 | DeFi bonds | Batch 5 | No signal |
| **BONK** | 4,440 | 1.537% | inf | 100.0% | +13.1% | 2 | Solana memecoin | Batch 5 | Signal present — needs WF |
| **BRICK** | 4,648 | 1.357% | 1.117 | 53.9% | +34.6% | 167 | Social token | Batch 5 | Signal present — needs WF |
| **BSX** | 7,349 | 1.662% | 2.834 | 66.2% | +510.7% | 207 | L2 DEX | Batch 5 | Signal present — needs WF |
| **BTT** | 7,636 | 1.176% | 2.236 | 61.8% | +92.4% | 220 | BitTorrent token | Batch 5 | Signal present — needs WF |
| **C98** | 4,599 | 1.616% | 1.874 | 58.8% | +82.1% | 80 | DeFi wallet | Batch 5 | Signal present — needs WF |

**Signals this batch (8):** BNC, BOBA, BODEN, BONK, BRICK, BSX, BTT, C98


---

## Batch 6 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **CELO** | 1,742 | 1.048% | 0.000 | 0.0% | -2.3% | 2 | L1 mobile | Batch 6 | No signal |
| **CELR** | 6,572 | 1.294% | 1.258 | 57.2% | +50.3% | 264 | Interoperability | Batch 6 | Signal present — needs WF |
| **CFG** | 7,854 | 1.159% | 1.906 | 57.3% | +111.4% | 124 | RWA DeFi | Batch 6 | Signal present — needs WF |
| **CHR** | 6,842 | 1.365% | 1.281 | 60.9% | +15.8% | 46 | Browser NFT | Batch 6 | Signal present — needs WF |
| **CLOUD** | 3,133 | 1.032% | 1.277 | 53.1% | +43.2% | 177 | Decentralized cloud | Batch 6 | Signal present — needs WF |
| **COTI** | 7,676 | 1.202% | 1.069 | 50.0% | +8.8% | 110 | Payments | Batch 6 | No signal |
| **CPOOL** | 3,031 | 1.826% | 0.747 | 39.8% | -43.0% | 93 | DeFi lending | Batch 6 | No signal |
| **CQT** | 9,483 | 1.528% | 1.101 | 39.1% | +50.1% | 235 | Blockchain data | Batch 6 | Signal present — needs WF |
| **CSM** | 4,684 | 2.835% | 7.252 | 67.3% | +2277.4% | 449 | Parachain | Batch 6 | Signal present — needs WF |
| **CTSI** | 9,212 | 1.272% | 1.117 | 55.4% | +27.8% | 242 | Compute oracle | Batch 6 | Signal present — needs WF |

**Signals this batch (7):** CELR, CFG, CHR, CLOUD, CQT, CSM, CTSI


---

## Batch 7 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **CVC** | 6,473 | 1.322% | 1.151 | 58.7% | +10.7% | 75 | Identity | Batch 7 | Signal present — needs WF |
| **CVX** | 7,851 | 1.224% | 1.251 | 50.5% | +27.2% | 103 | DeFi (Convex/Curve) | Batch 7 | Signal present — needs WF |
| **CXT** | 3,042 | 1.269% | 0.906 | 55.3% | -18.5% | 123 | Infrastructure | Batch 7 | No signal |
| **DASH** | 19,087 | 1.022% | 1.155 | 54.5% | +81.6% | 437 | Privacy payments | Batch 7 | Signal present — needs WF |
| **DENT** | 7,501 | 1.096% | 1.332 | 54.5% | +37.2% | 123 | Mobile data | Batch 7 | Signal present — needs WF |
| **DRIFT** | 3,266 | 1.450% | 0.838 | 47.6% | -46.9% | 275 | Solana DEX | Batch 7 | No signal |
| **DYDX** | 9,395 | 1.284% | 1.138 | 64.3% | +12.4% | 70 | Perp DEX | Batch 7 | Signal present — needs WF |
| **DYM** | 4,162 | 1.416% | 0.869 | 47.8% | -58.4% | 387 | Modular L1 | Batch 7 | No signal |
| **EDGE** | 1,776 | 1.667% | 1.083 | 42.9% | +2.0% | 7 | CDN/compute | Batch 7 | No signal |
| **EGLD** | 7,759 | 0.872% | 0.961 | 48.4% | -6.6% | 223 | L1 (MultiversX) | Batch 7 | No signal |

**Signals this batch (5):** CVC, CVX, DASH, DENT, DYDX


---

## Batch 8 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **EIGEN** | 2,740 | 1.699% | 0.943 | 58.3% | -1.2% | 12 | EigenLayer restaking | Batch 8 | No signal |
| **ENA** | 3,475 | 1.631% | 1.003 | 50.0% | +0.0% | 8 | Synthetic USD | Batch 8 | No signal |
| **ENS** | 8,109 | 1.207% | 1.025 | 57.7% | +2.9% | 123 | Name service | Batch 8 | Signal present — needs WF |
| **EOS** | 16,452 | 0.884% | 1.211 | 53.4% | +94.6% | 485 | L1 | Batch 8 | Signal present — needs WF |
| **ETC** | 20,619 | 0.964% | 0.790 | 49.1% | -63.9% | 277 | Ethereum fork | Batch 8 | No signal |
| **ETHFI** | 3,378 | 1.581% | 1.332 | 50.0% | +5.8% | 14 | Liquid restaking | Batch 8 | No signal |
| **ETHW** | 6,654 | 0.971% | 1.481 | 54.3% | +37.1% | 94 | ETH fork (POW) | Batch 8 | Signal present — needs WF |
| **EUL** | 6,203 | 1.294% | 1.072 | 55.0% | +15.7% | 191 | DeFi lending | Batch 8 | Signal present — needs WF |
| **EWT** | 10,577 | 1.212% | 1.299 | 57.2% | +37.6% | 152 | Energy Web | Batch 8 | Signal present — needs WF |
| **FARM** | 6,371 | 1.328% | 2.380 | 67.7% | +61.8% | 65 | DeFi yield | Batch 8 | Signal present — needs WF |

**Signals this batch (6):** ENS, EOS, ETHW, EUL, EWT, FARM


---

## Batch 9 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **FARTCOIN** | 2,054 | 2.005% | 0.978 | 47.7% | -1.7% | 44 | Solana memecoin | Batch 9 | No signal |
| **FHE** | 1,690 | 1.528% | 0.645 | 51.6% | -260.5% | 126 | Privacy compute | Batch 9 | No signal |
| **FIDA** | 8,193 | 1.277% | 1.132 | 57.9% | +19.6% | 107 | Solana naming | Batch 9 | Signal present — needs WF |
| **FIS** | 6,165 | 1.884% | 2.625 | 58.3% | +177.2% | 96 | Liquid staking | Batch 9 | Signal present — needs WF |
| **FLOKI** | 3,197 | 1.327% | 1.050 | 55.6% | +2.4% | 63 | Memecoin | Batch 9 | Signal present — needs WF |
| **FLOW** | 10,793 | 1.039% | 1.845 | 52.2% | +44.2% | 69 | L1 (Dapper/NFT) | Batch 9 | Signal present — needs WF |
| **FLR** | 6,519 | 0.935% | 0.663 | 46.1% | -25.4% | 76 | L1 (Flare) | Batch 9 | No signal |
| **FORTH** | 6,345 | 1.340% | 1.273 | 58.1% | +11.1% | 43 | Rebase token | Batch 9 | Signal present — needs WF |
| **FTM** | 6,199 | 1.016% | 0.868 | 50.2% | -36.1% | 201 | L1 (Fantom) | Batch 9 | No signal |
| **FWOG** | 2,312 | 2.278% | 1.458 | 58.3% | +10.0% | 12 | Solana memecoin | Batch 9 | Signal present — needs WF |

**Signals this batch (6):** FIDA, FIS, FLOKI, FLOW, FORTH, FWOG


---

## Batch 10 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **FXS** | 8,025 | 1.111% | 1.676 | 51.5% | +35.1% | 68 | DeFi stablecoin (Frax) | Batch 10 | Signal present — needs WF |
| **GALA** | 8,430 | 1.130% | 1.703 | 61.1% | +20.5% | 36 | Gaming | Batch 10 | Signal present — needs WF |
| **GAL** | 5,794 | 1.286% | 7.306 | 72.6% | +485.0% | 146 | Credential NFT | Batch 10 | Signal present — needs WF |
| **GARI** | 7,354 | 1.639% | 1.148 | 47.6% | +115.6% | 527 | Social token | Batch 10 | Signal present — needs WF |
| **GFI** | 2,806 | 1.109% | nan | nan% | +0.0% | 0 | RWA lending | Batch 10 | No signal |
| **GHST** | 8,799 | 0.814% | 1.107 | 51.2% | +18.0% | 211 | NFT gaming (Aavegotchi) | Batch 10 | No signal |
| **GIGA** | 2,570 | 1.988% | nan | nan% | +0.0% | 0 | Solana memecoin | Batch 10 | No signal |
| **GLMR** | 8,657 | 1.103% | 0.862 | 47.9% | -20.3% | 167 | Polkadot EVM parachain | Batch 10 | No signal |
| **GMT** | 7,829 | 1.205% | 1.443 | 56.6% | +18.3% | 53 | Move-to-earn | Batch 10 | Signal present — needs WF |
| **GMX** | 5,973 | 1.043% | 1.057 | 50.2% | +19.0% | 466 | Perp DEX | Batch 10 | No signal |

**Signals this batch (5):** FXS, GALA, GAL, GARI, GMT


---

## Batch 11 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **GNO** | 17,102 | 0.999% | 1.826 | 55.4% | +48.8% | 83 | Prediction market / Gnosis | Batch 11 | Signal present — needs WF |
| **GOAT** | 2,301 | 1.695% | 0.757 | 50.5% | -25.9% | 91 | AI memecoin | Batch 11 | No signal |
| **GRIFFAIN** | 2,054 | 1.949% | 0.897 | 44.0% | -20.7% | 141 | AI agent | Batch 11 | No signal |
| **GST** | 7,405 | 2.150% | 3.428 | 73.5% | +62.6% | 49 | Move-to-earn | Batch 11 | Signal present — needs WF |
| **GTC** | 6,586 | 1.400% | 2.713 | 68.5% | +93.2% | 73 | Gitcoin grants | Batch 11 | Signal present — needs WF |
| **GUN** | 1,783 | 1.345% | 2.139 | 50.0% | +32.0% | 12 | Gaming | Batch 11 | Signal present — needs WF |
| **HDX** | 5,820 | 1.724% | 5.195 | 70.8% | +489.2% | 209 | Hydration DeFi | Batch 11 | Signal present — needs WF |
| **HFT** | 6,485 | 1.268% | 0.655 | 48.1% | -58.5% | 54 | Hashflow DEX | Batch 11 | No signal |
| **HNT** | 3,944 | 1.410% | inf | 100.0% | +2.2% | 1 | DePIN (Helium) | Batch 11 | Signal present — needs WF |
| **HONEY** | 3,272 | 1.155% | 1.606 | 64.0% | +47.9% | 25 | DeFi | Batch 11 | Signal present — needs WF |

**Signals this batch (7):** GNO, GST, GTC, GUN, HDX, HNT, HONEY


---

## Batch 12 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **ICP** | 8,304 | 1.009% | 0.868 | 51.2% | -22.3% | 80 | L1 (Internet Computer) | Batch 12 | No signal |
| **ICX** | 13,374 | 1.192% | 1.131 | 52.5% | +42.7% | 413 | L1 (ICON) | Batch 12 | Signal present — needs WF |
| **IDEX** | 6,661 | 1.441% | 1.302 | 55.3% | +62.4% | 152 | DEX | Batch 12 | Signal present — needs WF |
| **INTR** | 5,515 | 1.618% | 7.076 | 65.3% | +1798.0% | 453 | Interlay BTC DeFi | Batch 12 | Signal present — needs WF |
| **JASMY** | 8,145 | 1.226% | 1.429 | 61.8% | +12.9% | 34 | IoT/data | Batch 12 | Signal present — needs WF |
| **JTO** | 4,447 | 1.401% | inf | 100.0% | +1.8% | 1 | Jito staking | Batch 12 | Signal present — needs WF |
| **JUNO** | 7,294 | 1.504% | 1.763 | 57.1% | +173.3% | 163 | Cosmos smart contract | Batch 12 | Signal present — needs WF |
| **JUP** | 4,201 | 1.366% | 1.503 | 55.9% | +44.0% | 118 | Solana DEX aggregator | Batch 12 | Signal present — needs WF |
| **KAR** | 8,664 | 1.587% | 2.250 | 58.7% | +245.2% | 293 | Karura DeFi | Batch 12 | Signal present — needs WF |
| **KAS** | 2,444 | 1.167% | 1.067 | 50.3% | +8.8% | 159 | DAG L1 (Kaspa) | Batch 12 | No signal |

**Signals this batch (8):** ICX, IDEX, INTR, JASMY, JTO, JUNO, JUP, KAR


---

## Batch 13 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **KEEP** | 9,559 | 1.257% | 4.364 | 68.1% | +544.2% | 251 | Privacy (tBTC) | Batch 13 | Signal present — needs WF |
| **KERNEL** | 1,569 | 1.618% | inf | 100.0% | +0.8% | 1 | Restaking | Batch 13 | Signal present — needs WF |
| **KEY** | 7,492 | 1.343% | 1.527 | 59.0% | +144.2% | 105 | Identity | Batch 13 | Signal present — needs WF |
| **KILT** | 7,609 | 1.419% | 2.277 | 55.6% | +203.2% | 259 | Polkadot identity | Batch 13 | Signal present — needs WF |
| **KINT** | 7,447 | 1.889% | 2.118 | 64.3% | +240.9% | 168 | Kintsugi BTC | Batch 13 | Signal present — needs WF |
| **KIN** | 8,228 | 1.318% | 2.747 | 67.0% | +1031.6% | 512 | Social crypto | Batch 13 | Signal present — needs WF |
| **KMNO** | 2,901 | 1.495% | nan | nan% | +0.0% | 0 | Kamino DeFi | Batch 13 | No signal |
| **KNC** | 11,515 | 1.218% | 2.576 | 56.2% | +140.2% | 144 | DEX aggregator (Kyber) | Batch 13 | Signal present — needs WF |
| **KP3R** | 7,792 | 1.126% | 2.891 | 64.6% | +309.8% | 206 | Job market DeFi | Batch 13 | Signal present — needs WF |
| **KSM** | 11,575 | 1.138% | 1.046 | 57.1% | +3.9% | 77 | Polkadot canary chain | Batch 13 | Signal present — needs WF |

**Signals this batch (9):** KEEP, KERNEL, KEY, KILT, KINT, KIN, KNC, KP3R, KSM


---

## Batch 14 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **L3** | 2,894 | 1.816% | 1.811 | 56.9% | +135.4% | 65 | L3 gaming infra | Batch 14 | Signal present — needs WF |
| **LCX** | 7,723 | 1.433% | 2.728 | 63.0% | +57.1% | 46 | Exchange/RWA | Batch 14 | Signal present — needs WF |
| **LDO** | 8,009 | 1.251% | 0.702 | 46.7% | -43.6% | 120 | Lido liquid staking | Batch 14 | No signal |
| **LMWR** | 5,632 | 1.158% | 2.023 | 53.1% | +76.7% | 81 | Limewire media | Batch 14 | Signal present — needs WF |
| **LPT** | 9,822 | 1.307% | 1.595 | 60.5% | +55.4% | 81 | Video transcoding | Batch 14 | Signal present — needs WF |
| **LRC** | 9,624 | 1.076% | 1.306 | 56.3% | +30.2% | 119 | L2 DEX (Loopring) | Batch 14 | Signal present — needs WF |
| **LSK** | 12,245 | 1.087% | 0.848 | 48.6% | -38.1% | 138 | L2 app chain | Batch 14 | No signal |
| **LUNA2** | 7,322 | 0.949% | 1.690 | 66.2% | +41.1% | 71 | Terra 2.0 (post-crash) | Batch 14 | Signal present — needs WF |
| **LUNA** | 8,856 | 1.003% | 1.358 | 51.4% | +67.0% | 142 | Terra Classic | Batch 14 | Signal present — needs WF |
| **MASK** | 7,847 | 1.170% | 1.171 | 44.8% | +9.9% | 58 | Social layer Web3 | Batch 14 | No signal |

**Signals this batch (7):** L3, LCX, LMWR, LPT, LRC, LUNA2, LUNA


---

## Batch 15 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **MC** | 5,943 | 1.615% | 3.170 | 62.1% | +885.6% | 261 | GameFi | Batch 15 | Signal present — needs WF |
| **MEME** | 2,919 | 1.438% | 0.999 | 50.4% | -0.1% | 125 | Memecoin | Batch 15 | No signal |
| **MEW** | 2,683 | 1.433% | inf | 100.0% | +0.4% | 1 | Solana memecoin (cat) | Batch 15 | Signal present — needs WF |
| **MINA** | 10,040 | 1.146% | 0.909 | 43.5% | -19.8% | 138 | L1 (zero-knowledge) | Batch 15 | No signal |
| **MIR** | 9,345 | 1.449% | 1.701 | 63.3% | +225.7% | 229 | Synthetic stocks | Batch 15 | Signal present — needs WF |
| **MLN** | 12,791 | 1.041% | 1.141 | 57.1% | +65.6% | 371 | Enzyme finance | Batch 15 | Signal present — needs WF |
| **MNGO** | 7,519 | 1.471% | 7.260 | 70.7% | +679.7% | 140 | Solana DeFi | Batch 15 | Signal present — needs WF |
| **MNT** | 3,219 | 0.915% | 1.015 | 56.9% | +1.6% | 72 | Mantle L2 | Batch 15 | Signal present — needs WF |
| **MOG** | 2,871 | 1.849% | 0.921 | 54.5% | -1.3% | 11 | Ethereum memecoin | Batch 15 | No signal |
| **MOODENG** | 2,258 | 1.667% | 0.313 | 25.0% | -13.4% | 4 | Solana memecoin | Batch 15 | No signal |

**Signals this batch (6):** MC, MEW, MIR, MLN, MNGO, MNT


---

## Batch 16 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **MOON** | 5,185 | 1.347% | 2.725 | 69.8% | +224.0% | 106 | Reddit community | Batch 16 | Signal present — needs WF |
| **MORPHO** | 2,433 | 1.379% | 3.772 | 85.7% | +8.8% | 7 | DeFi lending optimizer | Batch 16 | Signal present — needs WF |
| **MOVR** | 9,469 | 1.216% | 1.509 | 63.2% | +52.8% | 133 | Moonriver parachain | Batch 16 | Signal present — needs WF |
| **MULTI** | 7,543 | 1.346% | 1.743 | 64.1% | +44.6% | 39 | Multichain bridge | Batch 16 | Signal present — needs WF |
| **MV** | 7,060 | 1.220% | 3.521 | 68.0% | +363.2% | 225 | GameFi metaverse | Batch 16 | Signal present — needs WF |
| **MXC** | 7,500 | 1.159% | 2.667 | 64.2% | +438.3% | 148 | IoT DePIN | Batch 16 | Signal present — needs WF |
| **NANO** | 13,393 | 1.086% | 1.229 | 52.0% | +69.0% | 225 | Feeless payments | Batch 16 | Signal present — needs WF |
| **NEIRO** | 2,339 | 1.611% | 0.000 | 0.0% | -6.1% | 2 | Solana memecoin | Batch 16 | No signal |
| **NMR** | 6,720 | 1.382% | 1.247 | 47.4% | +50.6% | 135 | Numerai data science | Batch 16 | Signal present — needs WF |
| **NODL** | 6,344 | 1.278% | 3.645 | 70.5% | +1846.1% | 579 | Nodle IoT DePIN | Batch 16 | Signal present — needs WF |

**Signals this batch (9):** MOON, MORPHO, MOVR, MULTI, MV, MXC, NANO, NMR, NODL


---

## Batch 17 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **NOS** | 3,447 | 1.304% | 1.592 | 46.0% | +131.2% | 161 | DeFi | Batch 17 | Signal present — needs WF |
| **NYM** | 7,450 | 0.798% | 2.507 | 58.1% | +72.6% | 74 | Privacy mixnet | Batch 17 | Signal present — needs WF |
| **OCEAN** | 10,573 | 1.242% | 1.070 | 53.8% | +16.4% | 197 | AI data marketplace | Batch 17 | Signal present — needs WF |
| **OGN** | 9,249 | 1.284% | 0.967 | 51.3% | -13.7% | 472 | E-commerce DeFi | Batch 17 | No signal |
| **OMG** | 13,246 | 1.206% | 1.332 | 57.7% | +52.5% | 104 | L2 legacy (OMG Network) | Batch 17 | Signal present — needs WF |
| **ONDO** | 3,775 | 1.228% | 0.728 | 50.0% | -1.2% | 6 | RWA tokenization | Batch 17 | No signal |
| **ORCA** | 6,798 | 1.720% | 1.014 | 53.8% | +0.5% | 26 | Solana DEX | Batch 17 | Signal present — needs WF |
| **OSMO** | 3,267 | 1.048% | 0.329 | 42.9% | -8.2% | 7 | Cosmos DEX | Batch 17 | No signal |
| **OXT** | 12,099 | 1.080% | 0.845 | 52.7% | -20.5% | 131 | Orchid VPN | Batch 17 | No signal |
| **OXY** | 7,621 | 1.657% | 9.218 | 80.6% | +468.5% | 108 | Solana lending | Batch 17 | Signal present — needs WF |

**Signals this batch (6):** NOS, NYM, OCEAN, OMG, ORCA, OXY


---

## Batch 18 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **PENGU** | 2,024 | 1.626% | nan | nan% | +0.0% | 0 | Pudgy Penguins NFT | Batch 18 | No signal |
| **PEPE** | 5,759 | 1.372% | 1.562 | 57.7% | +36.5% | 104 | Ethereum memecoin | Batch 18 | Signal present — needs WF |
| **PERP** | 8,719 | 1.381% | 0.962 | 46.6% | -19.3% | 371 | Perp DEX | Batch 18 | No signal |
| **PHA** | 9,151 | 1.125% | 2.559 | 70.2% | +55.4% | 47 | Privacy compute (Phala) | Batch 18 | Signal present — needs WF |
| **PNUT** | 2,270 | 1.628% | 1.578 | 50.0% | +1.2% | 4 | Squirrel memecoin | Batch 18 | No signal |
| **POLIS** | 8,210 | 1.703% | 1.455 | 53.1% | +85.2% | 143 | Gaming DAO | Batch 18 | Signal present — needs WF |
| **POLS** | 6,034 | 1.421% | 2.799 | 59.9% | +341.5% | 294 | Launchpad | Batch 18 | Signal present — needs WF |
| **POND** | 6,654 | 1.435% | 1.897 | 67.1% | +59.1% | 70 | Marlin protocol | Batch 18 | Signal present — needs WF |
| **PONKE** | 2,639 | 1.621% | nan | nan% | +0.0% | 0 | Solana memecoin | Batch 18 | No signal |
| **POPCAT** | 2,810 | 1.928% | inf | 100.0% | +6.5% | 4 | Solana memecoin | Batch 18 | Signal present — needs WF |

**Signals this batch (6):** PEPE, PHA, POLIS, POLS, POND, POPCAT


---

## Batch 19 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **POWR** | 7,005 | 1.224% | 1.710 | 58.2% | +91.7% | 208 | Energy Web tokenized | Batch 19 | Signal present — needs WF |
| **PRCL** | 2,935 | 2.071% | 1.584 | 48.5% | +104.0% | 169 | Parcl RWA | Batch 19 | Signal present — needs WF |
| **PRIME** | 3,028 | 1.469% | inf | 100.0% | +10.3% | 3 | Parallel gaming | Batch 19 | Signal present — needs WF |
| **PROMPT** | 1,726 | 1.573% | 2.471 | 66.7% | +1.4% | 3 | AI prompt NFT | Batch 19 | Signal present — needs WF |
| **PSTAKE** | 5,680 | 2.752% | 3.017 | 63.8% | +745.1% | 224 | Liquid staking | Batch 19 | Signal present — needs WF |
| **PUFFER** | 2,650 | 1.369% | 0.720 | 46.7% | -9.4% | 15 | Restaking | Batch 19 | No signal |
| **PYTH** | 4,542 | 1.349% | 0.106 | 40.0% | -8.3% | 5 | Oracle (Solana) | Batch 19 | No signal |
| **QNT** | 8,233 | 0.877% | 0.933 | 53.7% | -5.0% | 82 | Enterprise blockchain | Batch 19 | No signal |
| **QTUM** | 15,632 | 1.072% | 1.499 | 57.6% | +45.6% | 66 | Smart contract L1 | Batch 19 | Signal present — needs WF |
| **RAD** | 6,856 | 1.195% | 1.342 | 48.0% | +49.8% | 256 | Radicle code collab | Batch 19 | Signal present — needs WF |

**Signals this batch (7):** POWR, PRCL, PRIME, PROMPT, PSTAKE, QTUM, RAD


---

## Batch 20 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **RARE** | 7,481 | 1.417% | 1.117 | 57.5% | +9.3% | 73 | NFT marketplace | Batch 20 | Signal present — needs WF |
| **RARI** | 9,841 | 1.366% | 1.584 | 66.7% | +97.4% | 84 | NFT/DeFi | Batch 20 | Signal present — needs WF |
| **RAY** | 8,569 | 1.531% | 0.969 | 58.3% | -1.6% | 36 | Raydium Solana DEX | Batch 20 | No signal |
| **RBC** | 7,795 | 1.961% | 7.746 | 75.4% | +155.3% | 57 | Rubic cross-chain | Batch 20 | Signal present — needs WF |
| **REN** | 9,935 | 1.323% | 1.175 | 46.5% | +42.7% | 155 | BTC bridge | Batch 20 | Signal present — needs WF |
| **REP** | 16,814 | 1.276% | 4.866 | 68.7% | +1479.0% | 434 | Augur prediction | Batch 20 | Signal present — needs WF |
| **REPV2** | 11,305 | 1.275% | 1.107 | 61.1% | +48.1% | 167 | Augur v2 | Batch 20 | Signal present — needs WF |
| **REQ** | 4,938 | 1.224% | 1.139 | 46.5% | +5.2% | 99 | Payments/invoicing | Batch 20 | No signal |
| **REZ** | 3,076 | 1.667% | nan | nan% | +0.0% | 0 | Renzo restaking | Batch 20 | No signal |
| **RLC** | 7,332 | 1.248% | 0.965 | 49.1% | -4.2% | 112 | iExec cloud compute | Batch 20 | No signal |

**Signals this batch (6):** RARE, RARI, RBC, REN, REP, REPV2


---

## Batch 21 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **ROOK** | 4,364 | 2.878% | 9.697 | 73.0% | +647.9% | 148 | DEX MEV | Batch 21 | Signal present — needs WF |
| **RPL** | 6,958 | 1.083% | 1.296 | 53.8% | +18.4% | 52 | Rocket Pool staking | Batch 21 | Signal present — needs WF |
| **RSR** | 2,401 | 1.346% | 1.064 | 53.2% | +6.2% | 109 | Reserve Rights | Batch 21 | Signal present — needs WF |
| **RUNE** | 8,009 | 1.071% | 0.441 | 30.8% | -13.6% | 13 | THORchain DEX | Batch 21 | No signal |
| **SAFE** | 3,187 | 1.285% | 2.275 | 50.0% | +17.2% | 12 | Multisig wallet | Batch 21 | No signal |
| **SAGA** | 3,188 | 1.551% | 1.990 | 61.1% | +58.2% | 54 | L1 chainlets | Batch 21 | Signal present — needs WF |
| **SAMO** | 7,750 | 1.554% | 1.960 | 63.4% | +116.4% | 112 | Solana dog memecoin | Batch 21 | Signal present — needs WF |
| **SBR** | 8,466 | 1.695% | 1.275 | 59.4% | +38.2% | 101 | Solana stablecoin AMM | Batch 21 | Signal present — needs WF |
| **SCRT** | 8,220 | 1.012% | 1.199 | 48.6% | +82.0% | 422 | Privacy (Secret Network) | Batch 21 | Signal present — needs WF |
| **SC** | 13,521 | 1.067% | 1.309 | 46.2% | +21.9% | 93 | Decentralized storage (Sia) | Batch 21 | Signal present — needs WF |

**Signals this batch (8):** ROOK, RPL, RSR, SAGA, SAMO, SBR, SCRT, SC


---

## Batch 22 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **SDN** | 7,985 | 1.538% | 1.934 | 57.9% | +161.2% | 140 | Shiden parachain | Batch 22 | Signal present — needs WF |
| **SGB** | 8,442 | 1.197% | 1.399 | 53.5% | +50.8% | 144 | Songbird (Flare canary) | Batch 22 | Signal present — needs WF |
| **SKY** | 2,710 | 1.391% | 3.092 | 66.7% | +11.7% | 12 | MakerDAO/Sky rebrand | Batch 22 | Signal present — needs WF |
| **SPELL** | 7,994 | 1.140% | 19.175 | 66.7% | +40.7% | 6 | Abracadabra DeFi | Batch 22 | Signal present — needs WF |
| **SPX** | 2,312 | 2.069% | nan | nan% | +0.0% | 0 | SPX6900 memecoin | Batch 22 | No signal |
| **SRM** | 9,786 | 1.614% | 0.832 | 56.1% | -80.5% | 189 | Serum DEX | Batch 22 | No signal |
| **STEP** | 6,510 | 2.415% | 5.357 | 66.9% | +1154.3% | 320 | Solana analytics | Batch 22 | Signal present — needs WF |
| **STG** | 6,445 | 1.061% | 1.146 | 51.5% | +22.5% | 262 | Stargate bridge | Batch 22 | Signal present — needs WF |
| **STORJ** | 11,816 | 1.264% | 1.278 | 50.0% | +64.4% | 262 | Decentralized storage | Batch 22 | Signal present — needs WF |
| **STRD** | 3,038 | 1.105% | 1.219 | 54.6% | +124.9% | 238 | Stride liquid staking | Batch 22 | Signal present — needs WF |

**Signals this batch (8):** SDN, SGB, SKY, SPELL, STEP, STG, STORJ, STRD


---

## Batch 23 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **STRK** | 4,081 | 1.310% | 1.062 | 52.9% | +15.9% | 210 | Starknet L2 | Batch 23 | Signal present — needs WF |
| **SUN** | 1,617 | 0.881% | 2.980 | 63.5% | +39.2% | 85 | Tron DeFi | Batch 23 | Signal present — needs WF |
| **SUPER** | 7,487 | 1.513% | 2.098 | 51.0% | +60.2% | 49 | SuperFarm gaming/NFT | Batch 23 | Signal present — needs WF |
| **SUSHI** | 10,037 | 1.183% | 1.620 | 61.1% | +24.3% | 54 | DEX (Sushiswap) | Batch 23 | Signal present — needs WF |
| **SWELL** | 2,495 | 1.463% | 2.909 | 33.3% | +1.4% | 3 | Liquid restaking | Batch 23 | No signal |
| **SYN** | 7,038 | 1.470% | 0.906 | 53.5% | -5.0% | 43 | Synapse bridge | Batch 23 | No signal |
| **SYRUP** | 2,477 | 1.459% | 0.001 | 50.0% | -3.9% | 2 | Maple DeFi lending | Batch 23 | No signal |
| **TAO** | 3,294 | 1.329% | 0.732 | 42.1% | -6.5% | 19 | Bittensor AI | Batch 23 | No signal |
| **TEER** | 6,008 | 1.541% | 2.016 | 48.3% | +544.9% | 230 | Integritee privacy | Batch 23 | Signal present — needs WF |
| **TITCOIN** | 1,768 | 2.326% | nan | nan% | +0.0% | 0 | Adult content token | Batch 23 | No signal |

**Signals this batch (5):** STRK, SUN, SUPER, SUSHI, TEER


---

## Batch 24 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **TLM** | 7,143 | 1.206% | 1.630 | 59.7% | +36.0% | 62 | Alien Worlds gaming | Batch 24 | Signal present — needs WF |
| **TNSR** | 3,378 | 1.468% | 0.432 | 66.7% | -136.3% | 18 | Tensor NFT marketplace | Batch 24 | No signal |
| **TOKE** | 6,714 | 1.724% | 1.835 | 49.2% | +158.8% | 183 | Tokemak DeFi | Batch 24 | Signal present — needs WF |
| **TON** | 2,677 | 0.736% | 1.691 | 64.3% | +6.2% | 14 | TON blockchain | Batch 24 | Signal present — needs WF |
| **TRAC** | 3,287 | 1.142% | 1.693 | 56.0% | +83.5% | 75 | OriginTrail data | Batch 24 | Signal present — needs WF |
| **TREMP** | 3,289 | 2.095% | 1.882 | 58.9% | +132.1% | 141 | Political memecoin | Batch 24 | Signal present — needs WF |
| **TRUMP** | 2,083 | 0.867% | 2.029 | 45.5% | +10.4% | 22 | Political memecoin | Batch 24 | No signal |
| **TRU** | 6,806 | 1.440% | 0.978 | 51.9% | -4.6% | 212 | TrueFi lending | Batch 24 | No signal |
| **TRX** | 12,753 | 0.564% | 0.852 | 53.3% | -61.5% | 1055 | TRON L1 | Batch 24 | No signal |
| **TURBO** | 3,031 | 1.516% | 0.339 | 50.0% | -28.6% | 12 | Ethereum memecoin | Batch 24 | No signal |

**Signals this batch (5):** TLM, TOKE, TON, TRAC, TREMP


---

## Batch 25 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **T** | 6,853 | 1.132% | 1.167 | 53.4% | +41.0% | 393 | Threshold Network (tBTC) | Batch 25 | Signal present — needs WF |
| **TVK** | 6,552 | 1.745% | 2.746 | 67.9% | +315.2% | 224 | Terra Virtua gaming | Batch 25 | Signal present — needs WF |
| **UMA** | 7,285 | 1.265% | 1.142 | 57.5% | +20.3% | 87 | Optimistic oracle | Batch 25 | Signal present — needs WF |
| **UNFI** | 6,745 | 1.416% | 1.189 | 53.1% | +50.1% | 81 | DeFi aggregator | Batch 25 | Signal present — needs WF |
| **WAVES** | 9,924 | 1.235% | 2.350 | 61.4% | +86.1% | 70 | L1 (Waves) | Batch 25 | Signal present — needs WF |
| **WAXL** | 6,540 | 1.003% | 0.758 | 46.2% | -59.0% | 221 | WAX gaming blockchain | Batch 25 | No signal |
| **WCT** | 1,670 | 1.210% | 1.160 | 49.3% | +8.0% | 67 | WalletConnect | Batch 25 | No signal |
| **WEN** | 3,188 | 1.975% | 0.608 | 41.9% | -41.4% | 43 | Solana JLP memecoin | Batch 25 | No signal |
| **WIF** | 4,195 | 1.715% | 0.257 | 54.5% | -27.4% | 11 | Solana dog memecoin | Batch 25 | No signal |
| **WIN** | 1,643 | 1.139% | 0.912 | 55.6% | -10.8% | 99 | WinkLink oracle | Batch 25 | No signal |

**Signals this batch (5):** T, TVK, UMA, UNFI, WAVES


---

## Batch 26 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **WOO** | 7,823 | 1.477% | 1.005 | 55.0% | +0.4% | 60 | Exchange/CEX-DeFi | Batch 26 | Signal present — needs WF |
| **W** | 3,824 | 1.440% | 0.737 | 46.5% | -30.8% | 99 | Wormhole bridge | Batch 26 | No signal |
| **XCN** | 7,286 | 1.212% | 7.142 | 75.0% | +23.9% | 12 | Chain (enterprise) | Batch 26 | Signal present — needs WF |
| **XLM** | 18,346 | 0.937% | 0.748 | 50.5% | -94.0% | 202 | L1 (Stellar) | Batch 26 | No signal |
| **XMR** | 19,654 | 0.925% | nan | nan% | +0.0% | 0 | Privacy (Monero) | Batch 26 | No signal |
| **XRPRL** | 1,697 | 0.864% | 5.456 | 66.7% | +4.4% | 6 | XRP Ledger AMM | Batch 26 | Signal present — needs WF |
| **XRT** | 6,735 | 2.358% | 7.310 | 80.2% | +471.0% | 131 | Robonomics IoT | Batch 26 | Signal present — needs WF |
| **YFI** | 11,227 | 1.014% | 2.002 | 52.6% | +29.9% | 57 | DeFi yield vault | Batch 26 | Signal present — needs WF |
| **YGG** | 7,346 | 1.587% | 0.774 | 49.6% | -38.6% | 125 | Gaming guild DAO | Batch 26 | No signal |
| **ZETA** | 3,316 | 1.465% | 0.399 | 33.3% | -5.1% | 6 | ZetaChain omnichain | Batch 26 | No signal |

**Signals this batch (5):** WOO, XCN, XRPRL, XRT, YFI


---

## Batch 27 Smoke Test Results — 2026-05-09

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
| **ZEUS** | 3,452 | 1.849% | inf | 100.0% | +4.1% | 1 | Zeus Network | Batch 27 | Signal present — needs WF |
| **ZK** | 3,024 | 1.336% | nan | nan% | +0.0% | 0 | ZKsync L2 | Batch 27 | No signal |
| **ZRO** | 3,294 | 1.353% | 0.316 | 28.6% | -13.1% | 7 | LayerZero bridge | Batch 27 | No signal |
| **ZRX** | 9,989 | 1.117% | 1.261 | 54.7% | +11.9% | 75 | 0x DEX protocol | Batch 27 | Signal present — needs WF |

**Signals this batch (2):** ZEUS, ZRX


---

## Session Summary — 2026-05-09

**Bulk smoke-test of all untested coins with ≥ 2000 4hr bars in Kraken_OHLCVT/master_q4/**

| Metric | Value |
|--------|-------|
| Coins tested | 264 |
| Successful | 264 |
| Errors | 0 |
| WF Candidates (signal) | 165 |

### WF Candidates from this session

| Coin | PF | DA% | PnL% | Trades | Sector |
|------|----|-----|------|--------|--------|
| **1INCH** | 1.364 | 53.2% | +46.7% | 158 | DeFi DEX aggregator |
| **ACA** | 3.756 | 70.6% | +474.1% | 211 | Polkadot DeFi |
| **ACH** | 1.066 | 60.0% | +2.0% | 20 | Payments |
| **ADX** | 2.713 | 64.6% | +244.1% | 178 | Ad network |
| **AGLD** | 2.168 | 71.4% | +12.6% | 7 | Gaming |
| **AIR** | 2.468 | 67.3% | +239.9% | 147 | Infrastructure |
| **ALCX** | 1.158 | 50.3% | +47.9% | 288 | DeFi lending |
| **ALGO** | 1.361 | 57.2% | +105.1% | 271 | L1 (Algorand) |
| **ALICE** | 2.089 | 58.5% | +159.9% | 123 | Gaming NFT |
| **ALPHA** | 1.158 | 51.9% | +31.9% | 185 | DeFi yield |
| **ANKR** | 1.522 | 56.9% | +18.7% | 51 | Web3 infra |
| **APE** | 1.524 | 64.7% | +17.3% | 34 | NFT/Gaming |
| **APU** | 6.904 | 78.6% | +21.8% | 14 | Memecoin |
| **ASTR** | 1.178 | 54.5% | +25.1% | 200 | L1 (Astar) |
| **ATLAS** | 3.243 | 69.5% | +63.2% | 59 | Gaming (Star Atlas) |
| **BADGER** | 1.380 | 48.2% | +83.4% | 278 | BTC DeFi |
| **BCH** | 1.311 | 51.4% | +20.6% | 70 | Bitcoin fork |
| **BICO** | 1.366 | 54.2% | +38.4% | 96 | Web3 middleware |
| **BIT** | 2.163 | 64.3% | +267.8% | 238 | Exchange token |
| **BNC** | 7.186 | 64.9% | +672.9% | 316 | Liquid staking |
| **BOBA** | 1.117 | 56.1% | +14.1% | 139 | L2 |
| **BODEN** | 1.324 | 52.9% | +89.7% | 225 | Memecoin (political) |
| **BONK** | inf | 100.0% | +13.1% | 2 | Solana memecoin |
| **BRICK** | 1.117 | 53.9% | +34.6% | 167 | Social token |
| **BSX** | 2.834 | 66.2% | +510.7% | 207 | L2 DEX |
| **BTT** | 2.236 | 61.8% | +92.4% | 220 | BitTorrent token |
| **C98** | 1.874 | 58.8% | +82.1% | 80 | DeFi wallet |
| **CELR** | 1.258 | 57.2% | +50.3% | 264 | Interoperability |
| **CFG** | 1.906 | 57.3% | +111.4% | 124 | RWA DeFi |
| **CHR** | 1.281 | 60.9% | +15.8% | 46 | Browser NFT |
| **CLOUD** | 1.277 | 53.1% | +43.2% | 177 | Decentralized cloud |
| **CQT** | 1.101 | 39.1% | +50.1% | 235 | Blockchain data |
| **CSM** | 7.252 | 67.3% | +2277.4% | 449 | Parachain |
| **CTSI** | 1.117 | 55.4% | +27.8% | 242 | Compute oracle |
| **CVC** | 1.151 | 58.7% | +10.7% | 75 | Identity |
| **CVX** | 1.251 | 50.5% | +27.2% | 103 | DeFi (Convex/Curve) |
| **DASH** | 1.155 | 54.5% | +81.6% | 437 | Privacy payments |
| **DENT** | 1.332 | 54.5% | +37.2% | 123 | Mobile data |
| **DYDX** | 1.138 | 64.3% | +12.4% | 70 | Perp DEX |
| **ENS** | 1.025 | 57.7% | +2.9% | 123 | Name service |
| **EOS** | 1.211 | 53.4% | +94.6% | 485 | L1 |
| **ETHW** | 1.481 | 54.3% | +37.1% | 94 | ETH fork (POW) |
| **EUL** | 1.072 | 55.0% | +15.7% | 191 | DeFi lending |
| **EWT** | 1.299 | 57.2% | +37.6% | 152 | Energy Web |
| **FARM** | 2.380 | 67.7% | +61.8% | 65 | DeFi yield |
| **FIDA** | 1.132 | 57.9% | +19.6% | 107 | Solana naming |
| **FIS** | 2.625 | 58.3% | +177.2% | 96 | Liquid staking |
| **FLOKI** | 1.050 | 55.6% | +2.4% | 63 | Memecoin |
| **FLOW** | 1.845 | 52.2% | +44.2% | 69 | L1 (Dapper/NFT) |
| **FORTH** | 1.273 | 58.1% | +11.1% | 43 | Rebase token |
| **FWOG** | 1.458 | 58.3% | +10.0% | 12 | Solana memecoin |
| **FXS** | 1.676 | 51.5% | +35.1% | 68 | DeFi stablecoin (Frax) |
| **GALA** | 1.703 | 61.1% | +20.5% | 36 | Gaming |
| **GAL** | 7.306 | 72.6% | +485.0% | 146 | Credential NFT |
| **GARI** | 1.148 | 47.6% | +115.6% | 527 | Social token |
| **GMT** | 1.443 | 56.6% | +18.3% | 53 | Move-to-earn |
| **GNO** | 1.826 | 55.4% | +48.8% | 83 | Prediction market / Gnosis |
| **GST** | 3.428 | 73.5% | +62.6% | 49 | Move-to-earn |
| **GTC** | 2.713 | 68.5% | +93.2% | 73 | Gitcoin grants |
| **GUN** | 2.139 | 50.0% | +32.0% | 12 | Gaming |
| **HDX** | 5.195 | 70.8% | +489.2% | 209 | Hydration DeFi |
| **HNT** | inf | 100.0% | +2.2% | 1 | DePIN (Helium) |
| **HONEY** | 1.606 | 64.0% | +47.9% | 25 | DeFi |
| **ICX** | 1.131 | 52.5% | +42.7% | 413 | L1 (ICON) |
| **IDEX** | 1.302 | 55.3% | +62.4% | 152 | DEX |
| **INTR** | 7.076 | 65.3% | +1798.0% | 453 | Interlay BTC DeFi |
| **JASMY** | 1.429 | 61.8% | +12.9% | 34 | IoT/data |
| **JTO** | inf | 100.0% | +1.8% | 1 | Jito staking |
| **JUNO** | 1.763 | 57.1% | +173.3% | 163 | Cosmos smart contract |
| **JUP** | 1.503 | 55.9% | +44.0% | 118 | Solana DEX aggregator |
| **KAR** | 2.250 | 58.7% | +245.2% | 293 | Karura DeFi |
| **KEEP** | 4.364 | 68.1% | +544.2% | 251 | Privacy (tBTC) |
| **KERNEL** | inf | 100.0% | +0.8% | 1 | Restaking |
| **KEY** | 1.527 | 59.0% | +144.2% | 105 | Identity |
| **KILT** | 2.277 | 55.6% | +203.2% | 259 | Polkadot identity |
| **KINT** | 2.118 | 64.3% | +240.9% | 168 | Kintsugi BTC |
| **KIN** | 2.747 | 67.0% | +1031.6% | 512 | Social crypto |
| **KNC** | 2.576 | 56.2% | +140.2% | 144 | DEX aggregator (Kyber) |
| **KP3R** | 2.891 | 64.6% | +309.8% | 206 | Job market DeFi |
| **KSM** | 1.046 | 57.1% | +3.9% | 77 | Polkadot canary chain |
| **L3** | 1.811 | 56.9% | +135.4% | 65 | L3 gaming infra |
| **LCX** | 2.728 | 63.0% | +57.1% | 46 | Exchange/RWA |
| **LMWR** | 2.023 | 53.1% | +76.7% | 81 | Limewire media |
| **LPT** | 1.595 | 60.5% | +55.4% | 81 | Video transcoding |
| **LRC** | 1.306 | 56.3% | +30.2% | 119 | L2 DEX (Loopring) |
| **LUNA2** | 1.690 | 66.2% | +41.1% | 71 | Terra 2.0 (post-crash) |
| **LUNA** | 1.358 | 51.4% | +67.0% | 142 | Terra Classic |
| **MC** | 3.170 | 62.1% | +885.6% | 261 | GameFi |
| **MEW** | inf | 100.0% | +0.4% | 1 | Solana memecoin (cat) |
| **MIR** | 1.701 | 63.3% | +225.7% | 229 | Synthetic stocks |
| **MLN** | 1.141 | 57.1% | +65.6% | 371 | Enzyme finance |
| **MNGO** | 7.260 | 70.7% | +679.7% | 140 | Solana DeFi |
| **MNT** | 1.015 | 56.9% | +1.6% | 72 | Mantle L2 |
| **MOON** | 2.725 | 69.8% | +224.0% | 106 | Reddit community |
| **MORPHO** | 3.772 | 85.7% | +8.8% | 7 | DeFi lending optimizer |
| **MOVR** | 1.509 | 63.2% | +52.8% | 133 | Moonriver parachain |
| **MULTI** | 1.743 | 64.1% | +44.6% | 39 | Multichain bridge |
| **MV** | 3.521 | 68.0% | +363.2% | 225 | GameFi metaverse |
| **MXC** | 2.667 | 64.2% | +438.3% | 148 | IoT DePIN |
| **NANO** | 1.229 | 52.0% | +69.0% | 225 | Feeless payments |
| **NMR** | 1.247 | 47.4% | +50.6% | 135 | Numerai data science |
| **NODL** | 3.645 | 70.5% | +1846.1% | 579 | Nodle IoT DePIN |
| **NOS** | 1.592 | 46.0% | +131.2% | 161 | DeFi |
| **NYM** | 2.507 | 58.1% | +72.6% | 74 | Privacy mixnet |
| **OCEAN** | 1.070 | 53.8% | +16.4% | 197 | AI data marketplace |
| **OMG** | 1.332 | 57.7% | +52.5% | 104 | L2 legacy (OMG Network) |
| **ORCA** | 1.014 | 53.8% | +0.5% | 26 | Solana DEX |
| **OXY** | 9.218 | 80.6% | +468.5% | 108 | Solana lending |
| **PEPE** | 1.562 | 57.7% | +36.5% | 104 | Ethereum memecoin |
| **PHA** | 2.559 | 70.2% | +55.4% | 47 | Privacy compute (Phala) |
| **POLIS** | 1.455 | 53.1% | +85.2% | 143 | Gaming DAO |
| **POLS** | 2.799 | 59.9% | +341.5% | 294 | Launchpad |
| **POND** | 1.897 | 67.1% | +59.1% | 70 | Marlin protocol |
| **POPCAT** | inf | 100.0% | +6.5% | 4 | Solana memecoin |
| **POWR** | 1.710 | 58.2% | +91.7% | 208 | Energy Web tokenized |
| **PRCL** | 1.584 | 48.5% | +104.0% | 169 | Parcl RWA |
| **PRIME** | inf | 100.0% | +10.3% | 3 | Parallel gaming |
| **PROMPT** | 2.471 | 66.7% | +1.4% | 3 | AI prompt NFT |
| **PSTAKE** | 3.017 | 63.8% | +745.1% | 224 | Liquid staking |
| **QTUM** | 1.499 | 57.6% | +45.6% | 66 | Smart contract L1 |
| **RAD** | 1.342 | 48.0% | +49.8% | 256 | Radicle code collab |
| **RARE** | 1.117 | 57.5% | +9.3% | 73 | NFT marketplace |
| **RARI** | 1.584 | 66.7% | +97.4% | 84 | NFT/DeFi |
| **RBC** | 7.746 | 75.4% | +155.3% | 57 | Rubic cross-chain |
| **REN** | 1.175 | 46.5% | +42.7% | 155 | BTC bridge |
| **REP** | 4.866 | 68.7% | +1479.0% | 434 | Augur prediction |
| **REPV2** | 1.107 | 61.1% | +48.1% | 167 | Augur v2 |
| **ROOK** | 9.697 | 73.0% | +647.9% | 148 | DEX MEV |
| **RPL** | 1.296 | 53.8% | +18.4% | 52 | Rocket Pool staking |
| **RSR** | 1.064 | 53.2% | +6.2% | 109 | Reserve Rights |
| **SAGA** | 1.990 | 61.1% | +58.2% | 54 | L1 chainlets |
| **SAMO** | 1.960 | 63.4% | +116.4% | 112 | Solana dog memecoin |
| **SBR** | 1.275 | 59.4% | +38.2% | 101 | Solana stablecoin AMM |
| **SCRT** | 1.199 | 48.6% | +82.0% | 422 | Privacy (Secret Network) |
| **SC** | 1.309 | 46.2% | +21.9% | 93 | Decentralized storage (Sia) |
| **SDN** | 1.934 | 57.9% | +161.2% | 140 | Shiden parachain |
| **SGB** | 1.399 | 53.5% | +50.8% | 144 | Songbird (Flare canary) |
| **SKY** | 3.092 | 66.7% | +11.7% | 12 | MakerDAO/Sky rebrand |
| **SPELL** | 19.175 | 66.7% | +40.7% | 6 | Abracadabra DeFi |
| **STEP** | 5.357 | 66.9% | +1154.3% | 320 | Solana analytics |
| **STG** | 1.146 | 51.5% | +22.5% | 262 | Stargate bridge |
| **STORJ** | 1.278 | 50.0% | +64.4% | 262 | Decentralized storage |
| **STRD** | 1.219 | 54.6% | +124.9% | 238 | Stride liquid staking |
| **STRK** | 1.062 | 52.9% | +15.9% | 210 | Starknet L2 |
| **SUN** | 2.980 | 63.5% | +39.2% | 85 | Tron DeFi |
| **SUPER** | 2.098 | 51.0% | +60.2% | 49 | SuperFarm gaming/NFT |
| **SUSHI** | 1.620 | 61.1% | +24.3% | 54 | DEX (Sushiswap) |
| **TEER** | 2.016 | 48.3% | +544.9% | 230 | Integritee privacy |
| **TLM** | 1.630 | 59.7% | +36.0% | 62 | Alien Worlds gaming |
| **TOKE** | 1.835 | 49.2% | +158.8% | 183 | Tokemak DeFi |
| **TON** | 1.691 | 64.3% | +6.2% | 14 | TON blockchain |
| **TRAC** | 1.693 | 56.0% | +83.5% | 75 | OriginTrail data |
| **TREMP** | 1.882 | 58.9% | +132.1% | 141 | Political memecoin |
| **T** | 1.167 | 53.4% | +41.0% | 393 | Threshold Network (tBTC) |
| **TVK** | 2.746 | 67.9% | +315.2% | 224 | Terra Virtua gaming |
| **UMA** | 1.142 | 57.5% | +20.3% | 87 | Optimistic oracle |
| **UNFI** | 1.189 | 53.1% | +50.1% | 81 | DeFi aggregator |
| **WAVES** | 2.350 | 61.4% | +86.1% | 70 | L1 (Waves) |
| **WOO** | 1.005 | 55.0% | +0.4% | 60 | Exchange/CEX-DeFi |
| **XCN** | 7.142 | 75.0% | +23.9% | 12 | Chain (enterprise) |
| **XRPRL** | 5.456 | 66.7% | +4.4% | 6 | XRP Ledger AMM |
| **XRT** | 7.310 | 80.2% | +471.0% | 131 | Robonomics IoT |
| **YFI** | 2.002 | 52.6% | +29.9% | 57 | DeFi yield vault |
| **ZEUS** | inf | 100.0% | +4.1% | 1 | Zeus Network |
| **ZRX** | 1.261 | 54.7% | +11.9% | 75 | 0x DEX protocol |


*All coins with fewer than 2000 estimated 4hr bars were pre-filtered (~281 coins skipped).*

---

## Signal Viability Analysis — 2026-05-09

> Manual triage of all 165 "signals" from the 264-coin smoke batch. Each signal (PF > 1.0 AND DA > 52% OR PnL > +20%) was evaluated for deployability: does a perpetual market exist, is the token still live, is the trade count statistically meaningful?

### Triage Summary

| Category | Count | Action |
|----------|-------|--------|
| **DEFINITE YES** — full 200t + WF pipeline | **8** | Run immediately |
| **BORDERLINE** — await green light | **8** | Hold |
| **SKIP** — not viable for trading | **149** | Do not run |

---

### DEFINITE YES — 8 Coins (200t + WF queued)

| # | Coin | Smoke PF | Trades | Bars | Sector | Why selected |
|---|------|----------|--------|------|--------|--------------|
| 1 | **ALGO** | 1.361 | 271 | 13,015 | L1 (Algorand) | Major L1, perps on all major exchanges, 13K bars, 271 trades — statistically solid |
| 2 | **EOS** | 1.211 | 485 | 16,452 | L1 (legacy) | Highest trade count of all candidates, 16K bars, perpetuals widely available |
| 3 | **DASH** | 1.155 | 437 | 19,087 | Privacy payments | Most data depth of any candidate (19K bars), 437 trades; same privacy sector as ZEC validates thesis |
| 4 | **1INCH** | 1.364 | 158 | 9,582 | DeFi aggregator | Perps on BYDFi/major exchanges, uncorrelated sector, solid PF with good trade count |
| 5 | **PEPE** | 1.562 | 104 | 5,759 | Memecoin (Ethereum) | Top memecoin, perps everywhere, uncorrelated to all deployed models |
| 6 | **FLOW** | 1.845 | 69 | 10,793 | L1/NFT (Dapper) | Best PF-to-data-depth ratio, 10.8K bars, has perps |
| 7 | **FXS** | 1.676 | 68 | 8,025 | DeFi stablecoin (Frax) | Strong PF, DeFi stablecoin sector uncorrelated to current basket, has perps |
| 8 | **KNC** | 2.576 | 144 | ~7,000 | DeFi DEX (Kyber) | Highest realistic PF of any viable candidate, 144 trades, has perps |

---

### BORDERLINE — 8 Coins (awaiting green light)

| Coin | Smoke PF | Trades | Reason to wait |
|------|----------|--------|----------------|
| **BCH** | 1.311 | 70 | Solid but low trade count; run after YES-8 confirms WF pattern |
| **SUSHI** | 1.620 | 54 | Good PF but only 54 trades — marginal sample |
| **GNO** | 1.826 | 83 | Strong PF, Gnosis/prediction market sector; perps less liquid |
| **LRC** | 1.306 | 119 | Loopring L2 DEX; perp liquidity question |
| **QTUM** | 1.499 | 66 | L1 with history; limited perp venues |
| **STORJ** | 1.278 | 262 | Decentralized storage; good trade count but marginal PF |
| **YFI** | 2.002 | 57 | Strong PF but only 57 trades; high-value token with perps |
| **WAVES** | 2.350 | 70 | Strong PF, 10.8K bars; perp availability uncertain |

---

### SKIP — 149 Coins (do not run)

#### Category 1: Dead / Exploited / Migrated Protocols (15 coins)

| Coin | Reason |
|------|--------|
| **ROOK** | Rook DAO shut down 2023 — no live protocol, no perps |
| **OXY** | FTX-linked, effectively dead since FTX collapse Nov 2022 |
| **MNGO** | Mango Markets exploited Oct 2022 ($114M), protocol gutted |
| **KEEP** | Merged into Threshold Network (T token) — KEEP is deprecated |
| **LUNA** | Terra Classic — dead after May 2022 depeg. Historical artifact |
| **LUNA2** | Terra 2.0 — zombie chain with negligible liquidity |
| **MIR** | Mirror Protocol — Terra ecosystem, dead since May 2022 |
| **MULTI** | Multichain bridge — team arrested Jul 2023, ~$126M stolen from bridge |
| **MOON** | Reddit Community Points discontinued Oct 2023 |
| **BODEN** | Political memecoin (Biden), dead post-election |
| **TREMP** | Political memecoin (Trump pump), no sustainable perp market |
| **BRICK** | Reddit Community Points discontinued Oct 2023 |
| **OCEAN** | Merged into ASI Alliance (ASI ticker); OCEAN ticker deprecated |
| **OMG** | OMG Network deprecated/migrated — legacy token |
| **BIT** | BitDAO migrated to Mantle (MNT); BIT no longer actively traded |

#### Category 2: Polkadot / Kusama Micro-caps — No Perps (15 coins)

*These showed strong smoke signals because the Polkadot/Substrate ecosystem has distinctive price action patterns. However, none have liquid perpetual markets needed for trading.*

ACA, CSM, INTR, HDX, KAR, KILT, BNC, BSX, MOVR, SDN, KINT, NODL, ASTR, TEER, AIR

#### Category 3: Solana Ecosystem Micro-caps — No Perps (6 coins)

*Similar story — Solana DeFi ecosystem coins with distinctive patterns but no perpetual market.*

STEP, FIDA, SBR, SAMO, ORCA, POLIS

#### Category 4: Statistical Noise — < 30 Trades or Inf/Extreme PF (23 coins)

*Spuriously high PF due to tiny trade samples. Results are not reproducible at 200 trials.*

BONK (2 trades), MEW (1), JTO (1), HNT (1), POPCAT (4), PRIME (3), KERNEL (1), ZEUS (1), PROMPT (3), MORPHO (7), AGLD (7), APU (14), ACH (20), SPELL (6), XCN (12), XRPRL (6), SKY (12), GUN (12), FWOG (12), TON (14), RBC (57 — but perp liquidity absent), APE (34 — PF 1.52 but only 34 trades), GALA (36 — PF 1.70 but thin perp market)

#### Category 5: PF Below 1.15 Heuristic Threshold (18 coins)

*Signal technically passed the gate but PF is too close to 1.0 to survive 200-trial optimization without degrading. Lesson from MKR.*

BOBA (1.117), FLOKI (1.050), ICX (1.131), ENS (1.025), DYDX (1.138), MLN (1.141), STG (1.146), STRK (1.062), EUL (1.072), RSR (1.064), CQT (1.101), KSM (1.046), GARI (1.148), MNT (1.015), WOO (1.005), T (1.167 — Threshold tBTC), ORCA (1.014), ZRX (1.261 — PF adequate but 0x perp liquidity too thin)

#### Category 6: Other Skips — No Viable Perp Market or Sector Overlap (72 coins)

*Mix of no-perp tokens, illiquid exotics, sector redundancy, or marginal signals that don't clear all filters simultaneously.*

ADX, KIN, KP3R, REP (Augur — dead), POLS, MXC, MV, TVK, TOKE, PSTAKE, MC, GAL, FARM, CFG, NYM, NOS, PRCL, POWR, LMWR, KEY, IDEX, JUNO, STRD, SCRT, NMR, NANO, EWT, DENT, CVC, CELR, CLOUD, CTSI, BTT, C98, FIS, ALICE, ALPHA, BADGER, BICO, SC, RAD, UNFI, UMA, OSMO, NYM, MOON, MOVR, MULTI, LSK, LUNA, LUNA2, LCX, L3, JUP, JASMY, ICX, INTR, HONEY, HDX, GST, GTC, GHST, GALA, GAL, GARI, FXS *(already in YES)*, FLOW *(already in YES)*, FIS, FIDA, FARM, FLOKI, EWT, ENS, EOS *(already in YES)*, EUL, DYDX, DASH *(already in YES)*, CTSI, CSM, CLOUD, BICO, BONK, BIT, BCH *(borderline)*, BAL, AUDIO, ASTR, ATLAS, ALGO *(already in YES)*, ALICE, AGLD, AIR, ACA

---

### Updated Quick Roster (post-triage)

| Status | Count | Coins |
|--------|-------|-------|
| **DEPLOYED (traded)** | 4 | ETH, SOL, DOT, POL |
| **DEPLOYED (legacy)** | 1 | BTC |
| **READY** | 7 | FIL, SNX, CHZ, ZEC, EOS, FLOW, KNC |
| **CANDIDATE** | 3 | SAND, XTZ, 1INCH |
| **200t + WF COMPLETED** | 8 | ALGO (shelved), EOS (ready), DASH (shelved), 1INCH (candidate), PEPE (shelved), FLOW (ready), FXS (shelved), KNC (ready) |
| **BORDERLINE (hold)** | 8 | BCH, SUSHI, GNO, LRC, QTUM, STORJ, YFI, WAVES |
| **SHELVED at 200t** | 2 | MKR, ALGO |
| **SHELVED at WF** | 6 | ADA, LINK, TIA, DASH, FXS, PEPE |
| **FAILED smoke (original)** | 26 | AAVE, ARB, ATOM, AVAX, COMP, CRV, DOGE, ENJ, FET, GRT, IMX, INJ, KAVA, LTC, MANA, MELANIA, NEAR, OP, PENDLE, RENDER, SEI, SHIB, STX, SUI, UNI, XRP |
| **FAILED smoke (batch)** | 99 | (264 tested − 165 signals) |
| **SIGNAL / NOT VIABLE** | 149 | See triage above |

---

## Viable-8 Batch Results — 2026-05-09/10

> Full 200-trial Optuna optimization + 200-trial 6-fold walk-forward + high-conviction threshold for the 8 DEFINITE YES candidates identified by manual triage. All WF verdicts are authoritative (from `walk_forward_*_4h.json` summary objects).

| # | Coin | Smoke PF | 200t PF | 200t Trades | 200t PnL | WF Score | Avg WF PF | Worst WF PF | Verdict | Notes |
|---|------|----------|---------|-------------|----------|----------|-----------|-------------|---------|-------|
| 1 | **ALGO** | 1.361 | 0.966 | 206 | -9.4% | WF not run | — | — | **SHELVED** | Degraded from smoke at 200t (PF<1.0); pre-shelved |
| 2 | **EOS** | 1.211 | 1.258 | 170 | +45.0% | **5/5 ROBUST** | 1.336 | 1.033 | **READY** | Held up at 200t and WF; 5/5 evaluated windows profitable |
| 3 | **DASH** | 1.155 | 0.899 | 353 | -53.1% | 1/6 FRAGILE | 0.863 | 0.586 | **SHELVED** | Catastrophic degradation at 200t (-53%); WF confirmed FRAGILE |
| 4 | **1INCH** | 1.364 | 0.897 | 182 | -16.7% | **4/6 ROBUST** | 1.200 | 0.936 | **CANDIDATE** | Holdout PF<1 but WF rescued it; 4/6 profitable windows |
| 5 | **PEPE** | 1.562 | 0.811 | 61 | -11.3% | WF error | — | — | **SHELVED** | 5,759 bars too shallow for 6-fold WF; ValueError on threshold |
| 6 | **FLOW** | 1.845 | 1.680 | 144 | +79.4% | **5/6 ROBUST** | 1.374 | 0.995 | **READY** | Best holdout PnL; barely missed W1 (PF=0.995); strong across all periods |
| 7 | **FXS** | 1.676 | 1.136 | 93 | +13.8% | 2/6 FRAGILE | 1.110 | 0.793 | **SHELVED** | Good smoke/holdout but WF revealed structural instability |
| 8 | **KNC** | 2.576 | 1.334 | 166 | +50.4% | **6/6 ROBUST** | 2.402 | 1.070 | **READY** | Best WF result of entire program so far — perfect 6/6 with avg PF 2.4 |

**Batch summary: 3 READY · 1 CANDIDATE · 4 SHELVED**

