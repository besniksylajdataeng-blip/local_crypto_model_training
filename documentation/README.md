# Crypto Innovate Labs — Documentation Library

> **Refresh:** 2026-05-08 (initial) · **2026-05-09 (ZEC 200t added — promoted to READY)** · **Project:** automated 4hr crypto prediction + trading on BYDFi · **Status:** 4 deployed + 4 ready + bot pending live · **Repo:** [github.com/besniksylajdataeng-blip/cil-documentation](https://github.com/besniksylajdataeng-blip/cil-documentation)

For a richer, searchable, interactive view of everything in this folder, **open [`index.html`](index.html) in your browser** (single file, no build step, no server needed — just double-click).

---

## How to use this library

- Quick lookup of a model or coin → `COIN_SCREENING_RESULTS.md`
- Current production state → `LOCAL_TRAINING_STATUS.md`
- Deploy a new model → `DEPLOYMENT_CHECKLIST.md`
- Why we trade the way we do → `OPTIMAL_STRATEGY.md` and `STRATEGY_EVOLUTION.md`
- Live trade analysis → `results_analysis.md`
- Bot framework state → `BOT_STATUS.md`
- VPS / Supabase capacity → `SERVER_RESOURCE_NEEDS.md`
- 1D macro R&D (paused) → `MACRO_MODEL_STATUS.md`
- Historical training plan (archived) → `TRAINING_PLAN.md`

Or just open `index.html` and use full-text search.

---

## File Map (grouped by category)

### Models & Coins
| File | One-line purpose |
|------|------------------|
| [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) | Master timeline + current model roster + cron schedule + decision log (now 61 steps through ZEC 200t promotion) |
| [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md) | Every one of the 41 coins ever tested with PF / DA / verdict / why-it-failed |
| [`MACRO_MODEL_STATUS.md`](MACRO_MODEL_STATUS.md) | Separate workstream for 1D+ macro models (currently paused) |

### Strategy & Trading
| File | One-line purpose |
|------|------------------|
| [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) | Deployed strategy spec: 50/50 split (Half A rides + Half B TPs at target), DCA -2%, BYDFi at 10× isolated |
| [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) | How the strategy went from v1 (TP at predicted) to v5 (50/50 split) — decision log with rationale at each step |
| [`results_analysis.md`](results_analysis.md) | Raw data for all 22 high-conviction trades: MAE/MFE/TTP/overshoots, scenario backtests |

### Bot
| File | One-line purpose |
|------|------------------|
| [`BOT_STATUS.md`](BOT_STATUS.md) | Bot MVP state, BYDFi migration plan, kill switches, asset whitelist |

### Infrastructure
| File | One-line purpose |
|------|------------------|
| [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) | Step-by-step to deploy a new model to production (use this for FIL/SNX/CHZ/ZEC this week) |
| [`SERVER_RESOURCE_NEEDS.md`](SERVER_RESOURCE_NEEDS.md) | VPS + Supabase capacity for 8 prediction pipelines + bot |

### Archive
| File | One-line purpose |
|------|------------------|
| [`TRAINING_PLAN.md`](TRAINING_PLAN.md) | Original BTC 1hr training plan from March 2026 — historical, mostly complete |

---

## Conventions

- **Dates:** ISO format (`2026-05-08`) for refresh dates; American (`04/29`) inside trade tables for parity with Supabase logs.
- **Model status badges:** `DEPLOYED` (green), `READY` (blue), `CANDIDATE` (yellow), `SHELVED` (red), `FAILED` (gray), `LEGACY` (gray) — matches the HTML dashboard.
- **Cross-references:** every doc has a "Related Docs" section pointing to logically-adjacent files.
- **Numbers:** PF = Profit Factor (gross wins / gross losses, fee-net); DA = Directional Accuracy on trades that fired; PnL = backtest cumulative return on the holdout window.
- **`q50_lowreg`:** the deployed model variant for every asset (an XGBoost quantile regression on the median, with low regularization). All other variants either failed walk-forward or were not robust across regimes.

---

## Status Summary (single-line verdict)

```
4 DEPLOYED (ETH, SOL, DOT, POL)
+ 4 READY for deploy this week (FIL, SNX, CHZ, ZEC)
+ 2 CANDIDATES pending 200t (SAND, XTZ)
+ 1 SHELVED at 200t (MKR — overfit)
+ 1 LEGACY (BTC — dashboard only)
+ 1 trading bot MVP (BYDFi adapter pending)
+ 1 macro model R&D workstream (paused)
= 8 total tradeable models when FIL/SNX/CHZ/ZEC go live
= 41 distinct coins ever tested
```

## Auto-update policy (locked in)

Every model run (smoke, walk-forward, 200-trial, deployment verification) triggers:
1. Update `COIN_SCREENING_RESULTS.md` and `LOCAL_TRAINING_STATUS.md` (and any other relevant doc)
2. Update `index.html` data arrays (so the dashboard never lies)
3. `git commit` with a descriptive message
4. `git push` to https://github.com/besniksylajdataeng-blip/cil-documentation

This is the single source of truth. Treat it like production code.
