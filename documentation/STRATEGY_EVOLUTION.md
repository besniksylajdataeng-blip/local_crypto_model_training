# Strategy Evolution — Decision Log v1 → v5

> **Doc refresh:** 2026-05-08 · **Purpose:** Why the trading strategy is what it is today (50/50 split on BYDFi at 10× isolated). Each version below is a real decision point with the rationale that led to the next.
> **Related docs:** [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) · [`results_analysis.md`](results_analysis.md) · [`BOT_STATUS.md`](BOT_STATUS.md)

---

## Strategy Roadmap at a Glance

| Version | Period | Strategy | Why it changed | Backtest return (19 non-BTC) |
|---------|--------|----------|----------------|------------------------------|
| **v1 — Take-Profit at predicted target** | 2026-04 (first 8 trades, paper) | Enter on signal, market order full position, set limit TP at `|predicted_pct|`, no SL, no DCA | Worked but left overshoots on the table | +291.9% (16-trade, +642.2% at 22 trades) |
| **v2 — Scenario C + -3% SL (full position)** | 2026-04 (mid-month) | Enter on signal, ride to 4hr candle close, -3% SL on full position | -30% drawdown on `DOT 04/13` was painful; rider concept could capture overshoots | +132% (10-trade only) |
| **v3 — 50/50 Scale-Out** | 2026-04-20..05-01 (legacy backtest baseline) | Enter full, -3% SL, **TP half at target**, move SL on rider half to BE | Cleanly captured most overshoots with no losing trades; safest math | **+784.0% (19 non-BTC)** |
| **v4 — DCA -2% (added to scale-out)** | 2026-04 (analysis only) | v3 + limit buy 50% at -2% before entry | DCA fills on 42% of trades; +2% better avg entry × 10× = +20% per fill | $14,155 (Half B alone) |
| **v5 — 50/50 Split: Half A (DCA + ride) + Half B (DCA + TP), DEPLOYED** | 2026-05 (live on BYDFi when bot ships) | Two parallel halves: A rides, B TPs at target; both DCA at -2%; no SL | Pure scale-out leaves $20K+ on the table per backtest. v5 captures most of it without surrendering Half B's guaranteed-target floor | **~$25,000 (~+2,400% expected, mid-point of $14,155 and $37,182)** |

---

## v1 — Take-Profit at Predicted Target

### What it was

```
ON high_conviction_signal:
  market_order(full bankroll, 10x isolated)
  set limit TP at |predicted_pct|
  hold until TP fills or 24hr timeout
```

### Why it was first

- Simplest possible "trust the model, lock in profit" approach
- Zero monitoring required after order placement
- One number to evaluate: did the target print?

### What it told us

- 8/8 then 16/16 then 22/22 high-conviction predictions printed within 24 hours
- Median time-to-print: 5.5 → 6.0 hours as data grew
- This was the proof that the model's directional signal was real

### Why it had to evolve

- The model's MFE is on average 4.2× the predicted magnitude — by exiting at the predicted target we were capturing only ~30% of the actual move
- DOT 04/16: predicted +0.98%, actual MFE +8.02% — we exited at the predicted +0.98% and watched the price keep running

---

## v2 — Scenario C (Ride to Candle Close) + -3% SL on Full Position

### What it was

```
ON high_conviction_signal:
  market_order(full bankroll, 10x isolated)
  set -3% SL on full position
  hold until 4hr candle close
  IF candle close in predicted direction AND past target -> exit at candle close (overshoot)
  IF candle close otherwise -> hold up to 24hr
```

### Why we tried it

- Rider concept (ride to candle close) captures the overshoots that v1 was leaving on the table
- -3% SL on the full position protects against the rare catastrophic reversal
- Empirically: 15/16 trades survived a -3% SL at the time of analysis (April 20)

### What we found

- DOT 04/13 had MAE of -6.93% — would have stopped out at -3% (taking a -30% hit at 10×) before eventually printing the SHORT target
- The -30% hit on a single trade decimates the compounding curve
- 10-trade backtest result: +132% (vs scale-out which would have been higher and avoided the stop-out entirely)

### Why we abandoned it

- The -3% SL hit on DOT 04/13 was the single biggest hit in the entire compounding sequence
- We realized that taking partial profit at the target FIRST (so the SL only applies to the half we keep riding) would have been strictly better

---

## v3 — 50/50 Scale-Out (DEPLOYED EARLY MAY)

### What it was

```
ON high_conviction_signal:
  market_order(full bankroll, 10x isolated)
  set -3% SL on full position
ON target_print:
  close 50% (locks in profit)
  move SL on remaining 50% to entry price (BE stop)
ON 4hr candle close:
  evaluate rider exit (candle close vs target)
ON 24hr timeout:
  close any remaining position
```

### Why this was a major step up

- Half-position taken at the target = guaranteed profit on every winning trade
- Rider half captures overshoots when they happen
- BE stop on the rider = worst-case rider outcome is $0, never a loss
- Combines the safety of v1 with the upside of v2

### Backtest result (19 non-BTC trades, $1,000 → $8,840 = +784.0%)

- 9/19 riders captured overshoots
- 8/19 riders captured partial moves (less than target but in the right direction)
- 2/19 riders hit the BE stop (POL 04/23 12:00 and POL 04/30 08:00, both ended -ve on 4hr close)
- **Zero losing trades, zero stop-outs**
- Average rider capture: 17/19 = 89.5%

### Why it had to evolve again

The MAE distribution at 22 trades degraded slightly (3 trades breached -3%, vs 1 at 16 trades). And the bot was about to switch exchanges (HyperLiquid → BYDFi) — wider liquidation distance on BYDFi (~9.2% vs ~5%) gave us more room to drop the -3% SL entirely. Combined with the v4 DCA insight, this opened the door to v5.

---

## v4 — DCA -2% Added (analysis-only, fed into v5)

### Insight

42% of non-BTC high-conviction trades dip 2%+ before printing. On those trades:
- Limit buy at -2% fills automatically
- Average entry improves by ~1% (midpoint of 0% and -2%)
- At 10×, +1% better entry = +10% more return per trade

### Tested DCA thresholds

| Threshold | Trigger rate | Result (Half-B-only) |
|-----------|--------------|----------------------|
| -1.0% | 14/19 (74%) | $13,133 |
| -1.5% | 9/19 (47%) | $12,776 |
| **-2.0%** | **8/19 (42%)** | **$14,155** ← chosen |
| -2.5% | 7/19 (37%) | $15,010 |
| -3.0% | 3/19 (16%) | $10,329 |

-2% is the sweet spot: triggers often enough (42%) and improves entry meaningfully (+10% per fill).

### Why DCA wasn't deployed standalone

By itself it just adds entries; without combining with the ride-overshoots logic of v3, it doesn't change the exit profile. We needed a composite strategy that combined DCA + scale-out + ride. That's v5.

---

## v5 — 50/50 Split: Half A (DCA + ride) + Half B (DCA + TP), DEPLOYED

### What it is

The currently-deployed strategy. See [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) for the full specification. Summary:

```
ON high_conviction_signal:
  # Half A — rides
  market_order(25% bankroll, leverage=10x_isolated)
  limit_buy at entry-2% for 25% bankroll       # Half A DCA

  # Half B — TPs at target
  market_order(25% bankroll, leverage=10x_isolated)
  limit_sell at predicted target for 25%       # Half B initial TP
  limit_buy at entry-2% for 25%                # Half B DCA

ON Half_B_DCA_fill:
  set limit_sell at target for the new portion (Half B fully TP'd at one target)

ON 4hr_candle_close:
  IF Half A pnl_pct >= target_pct: close Half A at market

ON dca_timeout (2hr):
  cancel unfilled DCA; market-enter the remaining 25% per half
ON position_timeout (24hr):
  close everything at market
```

### Why this beats v3

| Metric | v3 (50/50 Scale-Out) | v5 (50/50 Split) |
|--------|----------------------|------------------|
| Half allocations | 50% per half (TP half, rider half) | 25% per half × 2 halves (each half = market + DCA portion) |
| DCA at -2% | No | **Yes** — both halves |
| SL on initial entry | -3% | **None** — Half B's TP order is the structural floor |
| Rider concept (BE stop) | Yes — moved SL on rider half to BE after TP fill | **No** — Half A just rides until candle close or 24hr |
| Half B has independent TP | No (full position TP, then rider) | **Yes** — Half B exits at target on its own |
| Catches DCA-improved entry | No | **Yes — +10% per fill on 42% of trades** |
| Backtest return (19 trades) | +784.0% | ~+2,400% (avg of $14,155 and $37,182) |

### Why no -3% SL?

- 22 trades of data, worst MAE -6.93% (well above -10% liquidation)
- BYDFi at 10× isolated: liquidation distance ~9.2% gives a ~25-30% buffer to liquidation from the worst-historical MAE
- Half B's TP order locks in profit on 50% of the bankroll on every winning trade — that's the structural floor, not the SL
- The print rate is 100% (22/22) — if it falls below 90%, re-enable -3% SL on the full position; below 87%, stop trading (see [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md))

### Why BYDFi (not HyperLiquid)

- HyperLiquid liquidation distance at 10× isolated: ~5%
- BYDFi liquidation distance at 10× isolated: ~9.2% (~85% wider buffer)
- HyperLiquid bot SDK was already integrated, but the swap to BYDFi only requires changing the order/position adapter (`order_manager.py`) — the rest of the bot stays the same. See [`BOT_STATUS.md`](BOT_STATUS.md).

### Trade-offs

| | Pro | Con |
|---|---|---|
| **No SL** | Maximum overshoot capture, no -30% hit on edge cases | If print rate breaks, loss is unbounded by SL — only by liquidation |
| **DCA -2%** | +10% per fill on 42% of trades | Doubles down before potential liquidation if print fails |
| **50/50 Halves** | Half B locks profit; Half A rides | Two halves means more orders to manage; more failure modes for the bot |

---

## What's Constant Across All Versions

- **Asset whitelist:** ETH, SOL, DOT, POL today (FIL, SNX, CHZ, ZEC this week). BTC excluded since 2026-04-20 (0/3 on 4hr direction).
- **Signal threshold filter:** `|predicted_pct| >= 0.50%` to be eligible for trading. Below that, even the deployed model's signals are too weak to clear the 0.04% round-trip fee comfortably.
- **Leverage:** 10× **isolated** (NEVER cross). Each trade is independent.
- **Position size:** 100% of trading bankroll per signal. Compounds aggressively.
- **No manual override:** the bot follows the rules; do not widen stops, do not exit early, do not skip signals based on gut feel.

---

## Failure Modes — When to Roll Back

| Trigger | Action |
|---------|--------|
| Print rate over rolling 10 trades drops below 90% | **Pause new entries**, send Telegram alert; review existing positions |
| Print rate drops below 87% | **STOP TRADING** (math goes break-even); switch to v3 with -3% SL |
| Any single trade liquidates | **STOP TRADING**; switch to v3 + -3% SL immediately; root-cause the failure |
| Any trade hits MAE worse than -7% (raw, not at 10×) | **Alert** — near-liquidation event on HyperLiquid liquidation math; tighten rules |
| BYDFi has API outage or downtime > 1 hour during open position | Manual intervention; consider migrating bot back to HyperLiquid as fallback |

---

## Related Docs

- [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — full deployed strategy spec
- [`results_analysis.md`](results_analysis.md) — raw 22-trade data + scenario backtests
- [`BOT_STATUS.md`](BOT_STATUS.md) — bot framework, BYDFi adapter status
- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — model roster (which assets feed signals to the bot)
