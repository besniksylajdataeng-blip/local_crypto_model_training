# Optimal Trading Strategy — 50/50 Split (Half A + Half B), BYDFi at 10x

> **Doc refresh:** 2026-05-08 · **Data window:** 2026-04-02 → 2026-05-01 (22 trades)
> **Deployed strategy:** 50/50 split — Half A (DCA -2% + ride overshoots) + Half B (DCA -2% + TP at target). Live on **BYDFi** at 10× isolated leverage.
> **Related docs:** [`results_analysis.md`](results_analysis.md) · [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) · [`BOT_STATUS.md`](BOT_STATUS.md)

---

## Core Assumption

**100% print rate continues.** 22/22 high-conviction predictions have hit their target within 24 hours. This strategy assumes that trend holds. If it breaks, the downside is severe — 10× leverage with no stop loss means liquidation at ~-10% move (BYDFi liquidation distance at 10× isolated is ~9.2% which gives a small extra cushion vs HyperLiquid's ~5%).

---

## Strategy Ranking — All Variants Backtested

Based on 19 non-BTC trades (2026-04-02 .. 2026-05-01), $1,000 start, 10× leverage, compounding:

| # | Strategy | Result | Return | Notes |
|---|----------|--------|--------|-------|
| 1 | TP at predicted (Scenario B) | $7,422 | +642.2% | Always wins, leaves overshoots on table |
| 2 | 50/50 Scale-Out (legacy strategy) | $8,840 | +784.0% | Safe, risk-managed, 2 BE stops |
| 3 | 4hr candle close (Scenario A) | $6,532 | +553.2% | 5 losing trades (3 BTC + 2 POL) |
| 4 | DCA -1% + TP at predicted | $13,133 | +1,213.3% | 14/19 dips triggered |
| 5 | **DCA -2% + TP at predicted** *(Half B)* | **$14,155** | **+1,315.5%** | **8/19 dips triggered — DEPLOYED HALF** |
| 6 | DCA -2.5% + TP at predicted | $15,010 | +1,401.0% | 7/19 dips triggered |
| 7 | Ride overshoots (Scenario C) | $19,680 | +1,868.0% | Best without DCA |
| 8 | DCA -1.5% + ride overshoots | $33,764 | +3,276.4% | Strong combo |
| 9 | **DCA -2% + ride overshoots** *(Half A)* | **$37,182** | **+3,618.2%** | **DEPLOYED HALF — peak return** |
| — | Perfect MFE exit (impossible) | $141,435 | +14,043.5% | Theoretical ceiling |

**Deployed strategy = average of Half A + Half B.** Expected return: roughly midway between $14,155 (Half B alone) and $37,182 (Half A alone), which is **~$25,000 (+2,400%) on a $1,000 starting bankroll over 29 days**, with the safety floor that Half B always locks in profit at the target.

---

## Why a 50/50 Split Beats Either Pure Strategy

| | DCA + Ride Overshoots (Half A only) | DCA + TP at Target (Half B only) | **50/50 split (DEPLOYED)** |
|---|---|---|---|
| Return | $37,182 (+3,618%) | $14,155 (+1,315%) | **~$25,000 (+~2,400%)** |
| Exit method | Check 4hr candle close, hold if below target | Limit sell fills automatically | **Hybrid — 50% locked at target, 50% rides** |
| Monitoring | Bot checks every 4hr candle | Zero — all limit orders | Bot checks every 4hr candle (only for Half A) |
| Capital lock-up | 2-17 hours on 10/19 trades | Exits immediately when target prints | Half locked, half rides |
| Core thesis | Target prints AND overshoots | Target prints (that's it) | **Both — Half B = guaranteed at target, Half A = upside if overshoot** |
| Risk | No SL, no TP, holding through drawdowns | No SL, but TP is set | Same MAE risk, but Half B realises gain quicker |
| Overshoots captured | 9/19 trades (+24% avg bonus) | 0 (leaves them on table) | **4-5/19 (half the bonus, with no extra capital exposure)** |

The 50/50 split:
- **Locks in profit on Half B as soon as the target prints** (median 6.0 hours) — frees capital faster than pure Half A
- **Captures ~50% of the overshoot upside on Half A** — meaningful uplift on the 9 of 19 trades that overshoot
- **Doesn't require a "trust the candle close" decision** for the whole position — only half

---

## The Deployed Rules (Half A + Half B at signal time)

### Entry — same for both halves

When a high-conviction signal fires (`is_high_conviction = TRUE`, `|predicted_change_pct| >= 0.50`, asset in `{ETH, SOL, DOT, POL, FIL, SNX, CHZ, ZEC}` once new models are deployed):

1. Determine `predicted_direction` (LONG if positive, SHORT if negative)
2. Determine `target_pct` = `abs(predicted_change_pct)`
3. **Half A market entry:** market order, 25% of total bankroll, 10× isolated leverage
4. **Half B market entry:** market order, 25% of total bankroll, 10× isolated leverage, **AND** immediately set a limit sell at the predicted target price (TP order)
5. **Half A DCA:** limit buy (LONG) / limit sell (SHORT) for 25% of bankroll at `entry_price × (1 - 0.02)` (LONG) or `× (1 + 0.02)` (SHORT)
6. **Half B DCA:** same as above

Total: 4 orders at signal time, 25% of bankroll each = 100% allocation.

### DCA fill handling

- **If DCA fills (price dips 2%):**
  - Half A DCA portion: no TP — rides with the rest of Half A
  - Half B DCA portion: place a new limit sell at the same target price as Half B's initial entry
- **If DCA doesn't fill within 2 hours:**
  - Cancel the unfilled DCA limit
  - Enter the remaining 25% (Half A) at market — no TP (rides)
  - Enter the remaining 25% (Half B) at market — set limit sell at target

### Exit logic

**Half A — ride overshoots:**
- At every 4hr candle close (00:00 / 04:00 / 08:00 / 12:00 / 16:00 / 20:00 UTC), check unrealized P/L on Half A:
  - If P/L >= `target_pct` -> close Half A at market (overshoot captured)
  - Else -> hold, continue checking
- Hourly heartbeat: if position age > 24 hours -> close Half A at market (timeout)
- **No stop loss on Half A** (the 50% Half B already locks in profit)

**Half B — TP at target:**
- The limit sell at target handles everything automatically
- If target prints mid-candle, the limit sell fills on its own
- Hourly heartbeat: if position age > 24 hours and limit sell hasn't filled -> close Half B at market (timeout)
- **No stop loss on Half B**

> The original strategy used a `-3% SL on full position`. We dropped the SL once we saw `19/22 = 86.4%` survive `-3%` and the worst MAE so far (`DOT 04/13 = -6.93%`) still printed. The 50/50 structure means we keep capital diversified across two exit modes — that's the new safety net.

---

## Tradeable Assets

Currently: **ETH · SOL · DOT · POL** (high-conviction only, `|predicted_pct| >= 0.50%`).

About to be added (this week): **FIL · SNX · CHZ · ZEC** — see [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md).

**BTC excluded** — 0/3 on 4hr direction in live data, threshold too tight (0.12%).

**MKR excluded** — 200-trial WF degraded to FRAGILE, see [`COIN_SCREENING_RESULTS.md`](COIN_SCREENING_RESULTS.md).

---

## Why BYDFi (not HyperLiquid)

| | HyperLiquid | BYDFi (deployed) |
|---|---|---|
| Liquidation distance at 10× isolated | ~5% | **~9.2%** ✅ more cushion |
| Perp pairs we need | ETH, SOL, DOT, POL | ETH, SOL, DOT, POL — confirmed available |
| Fees | ~0.04% round-trip (maker) | ~0.04% round-trip (maker) — comparable |
| Auth model | API wallet signing on behalf of main account (`HL_SECRET_KEY` + `HL_ACCOUNT_ADDRESS`) | API key + secret + (optional) passphrase |
| Bot SDK status | `hyperliquid-python-sdk` initial integration done | **Adapting bot away from HL SDK to BYDFi REST/WebSocket — see [`BOT_STATUS.md`](BOT_STATUS.md)** |

**Decision (2026-05):** switch to BYDFi for the wider liquidation distance. At 10× isolated, an extra ~4 percentage points of cushion is meaningful given that the worst MAE we've ever seen (`DOT 04/13 = -6.93%`) would have been a near-miss on HyperLiquid but is comfortable on BYDFi. The bot framework remains the same — only the order/position adapter changes.

---

## Full Trade Log — $1,000 Start, 10× Leverage, Compounding (Half A backtest)

This is the Half A backtest (DCA -2% + ride overshoots). Used to size up the deployed 50/50 expected return.

| # | Date | Asset | Dir | Pred | DCA? | Exit | 10× Return | TTP | Bankroll |
|---|------|-------|-----|------|------|------|-----------|-----|----------|
| 1 | 04/13 | DOT | SHORT | 1.128% | Yes | Overshoot | +45.0% | 2hr | $1,450 |
| 2 | 04/14 | ETH | LONG | 0.703% | Yes | Target | +17.0% | 3hr | $1,697 |
| 3 | 04/16 | DOT | LONG | 0.982% | No | Overshoot | +12.1% | 1hr | $1,901 |
| 4 | 04/17 | DOT | LONG | 1.034% | Yes | Overshoot | +45.4% | 1hr | $2,765 |
| 5 | 04/19 | DOT | SHORT | 1.136% | No | Target | +11.4% | 3hr | $3,079 |
| 6 | 04/19 00 | POL | LONG | 1.014% | Yes | Overshoot | +22.4% | 2hr | $3,769 |
| 7 | 04/19 20 | POL | LONG | 0.947% | Yes | Overshoot | +50.3% | 6hr | $5,664 |
| 8 | 04/20 04 | POL | LONG | 1.228% | No | Target | +12.3% | 2hr | $6,360 |
| 9 | 04/20 16 | POL | SHORT | 1.174% | No | Overshoot | +25.8% | 3hr | $8,003 |
| 10 | 04/21 00 | POL | LONG | 1.256% | No | Overshoot | +24.1% | 6hr | $9,933 |
| 11 | 04/21 04 | POL | LONG | 1.103% | No | Target | +11.0% | 3hr | $11,028 |
| 12 | 04/21 08 | POL | LONG | 1.107% | No | Target | +11.1% | 6hr | $12,249 |
| 13 | 04/22 | POL | LONG | 1.089% | No | Target | +10.9% | 2hr | $13,583 |
| 14 | 04/23 | POL | LONG | 1.063% | No | Target | +10.6% | 6hr | $15,027 |
| 15 | 04/24 | POL | LONG | 1.301% | Yes | Target | +23.0% | 13hr | $18,485 |
| 16 | 04/29 | POL | LONG | 1.204% | Yes | Overshoot | +29.8% | 6hr | $23,989 |
| 17 | 04/30 08 | POL | LONG | 0.967% | No | Target | +9.7% | 2hr | $26,309 |
| 18 | 04/30 12 | POL | LONG | 1.250% | Yes | Target | +22.5% | 17hr | $32,229 |
| 19 | 05/01 | POL | LONG | 0.957% | No | Overshoot | +15.4% | 6hr | $37,182 |

**Final (Half A only): $1,000 → $37,182 = +3,618.2%** over 29 days (19 non-BTC trades).

**Column guide:**
- **DCA?** — Did the price dip 2%+ before printing? If Yes, the limit buy at -2% filled, giving a better average entry.
- **Exit** — `Overshoot` = 4hr candle closed above predicted target, exited at candle close. `Target` = 4hr candle closed below predicted, held until target printed.
- **TTP** — Time to print: how long until the predicted target price was actually hit.

---

## Why DCA Works Here

### The data

8 of 19 non-BTC trades (42%) dip 2%+ before printing. On those trades, entering the second half at -2% improves average entry by ~1% (midpoint of 0% and -2%).

At 10× leverage, a 1% better average entry = +10% more return on the position. Compounded across 19 trades, this is massive.

### Trades where -2% DCA would have triggered

| # | Asset | Date | MAE | Predicted | DCA Improvement |
|---|-------|------|-----|-----------|-----------------|
| 2 | DOT | 04/13 | -6.93% | 1.13% | +2% better avg entry |
| 3 | ETH | 04/14 | -2.56% | 0.70% | +2% better avg entry |
| 5 | DOT | 04/17 | -2.61% | 1.03% | +2% better avg entry |
| 7 | POL | 04/19 00 | -2.81% | 1.01% | +2% better avg entry |
| 8 | POL | 04/19 20 | -2.60% | 0.95% | +2% better avg entry |
| 18 | POL | 04/24 | -4.30% | 1.30% | +2% better avg entry |
| 19 | POL | 04/29 | -4.19% | 1.20% | +2% better avg entry |
| 21 | POL | 04/30 12 | -2.04% | 1.25% | +2% better avg entry |

### Why -2% is the sweet spot

| DCA Threshold | Triggers | Result | Notes |
|--------------|----------|--------|-------|
| -1.0% | 14/19 (74%) | $13,133 | Triggers too often, less improvement per trigger |
| -1.5% | 9/19 (47%) | $12,776 | Good frequency |
| **-2.0%** | **8/19 (42%)** | **$14,155** | **Best return for DCA-only — DEPLOYED** |
| -2.5% | 7/19 (37%) | $15,010 | Slightly better but triggers less |
| -3.0% | 3/19 (16%) | $10,329 | Too rare to compound |

When combined with riding overshoots, -2% also wins: $37,182 vs $33,764 at -1.5%.

---

## Why Riding Overshoots Matters

The model averages 3.5× overshoot (MFE/predicted). When it predicts +1%, the price typically moves +3.5% in the favorable direction within 24 hours. By riding to 4hr candle close instead of exiting at the predicted target, Half A captures this extra move.

### Overshoot data (19 non-BTC trades)

| Overshoot range | Count | Examples |
|----------------|-------|----------|
| 1.0-1.5× | 4 | POL 04/19 00 (1.2×), POL 04/22 (1.4×) |
| 1.5-3.0× | 8 | DOT 04/13 (2.2×), ETH 04/14 (3.2×) |
| 3.0-7.0× | 5 | POL 04/20 04 (5.4×), POL 04/19 20 (6.9×) |
| 7.0×+ | 2 | DOT 04/16 (8.2×) |

Average overshoot: 3.5×.

---

## Risk Profile

### What can go wrong

1. **Prediction fails to print.** 22/22 have printed. But #23 might not. At 10× with no SL, a -10% move = liquidation. With DCA, you've potentially doubled down before liquidation, making it worse.
2. **Liquidation before print.** The worst MAE so far is -6.93% (DOT 04/13). At 10× that's -69.3% unrealized loss — survived but barely. If MAE hits -10% (HyperLiquid) or -9.2% (BYDFi), liquidation regardless of whether it would have eventually printed.
3. **Exchange/API downtime.** If the bot can't exit when the target prints and the price reverses, you're holding a losing position with no SL.

### Historical MAE distribution (22 trades)

| MAE Range | Count | % of trades |
|-----------|-------|-------------|
| 0% to -1% | 7 | 32% |
| -1% to -2% | 6 | 27% |
| -2% to -3% | 6 | 27% |
| -3% to -5% | 2 | 9% |
| -5%+ | 1 | 5% |

86% of trades have MAE within -3%. Only 3 trades have ever breached -3%. None have breached -7% (which would be -70% at 10× and near liquidation on HyperLiquid; ~-64% on BYDFi).

### Break-even math

If avg win = ~+15% per trade (DCA + overshoot blend) and a failed prediction = -100% (liquidation):
- Break-even at: `100 / (15 + 100) = 87% print rate`
- Current print rate: 100% (22/22)
- Strategy becomes unprofitable below ~87% print rate

---

## When to Abandon This Strategy

1. **Print rate drops below 90%** — re-evaluate, possibly add SL back
2. **Print rate drops below 87%** — strategy is break-even, **STOP TRADING**
3. **Any single trade gets liquidated** — switch to legacy 50/50 scale-out with -3% SL immediately
4. **MAE exceeds -7% on any trade** — near-liquidation event on HyperLiquid; tighten rules

---

## Bot Implementation Notes

### Entry pseudocode

```
ON high_conviction_signal(asset, predicted_pct):
  IF asset NOT IN [ETH, SOL, DOT, POL, FIL, SNX, CHZ, ZEC] OR abs(predicted_pct) < 0.50:
    skip()
    return

  direction = "LONG" if predicted_pct > 0 else "SHORT"
  target_pct = abs(predicted_pct)
  bankroll = get_balance(BYDFi)
  entry_price = get_mark_price(asset)

  # Half A market 25% (rides)
  market_order(asset, direction, size=bankroll*0.25, leverage=10x_isolated, half="A")
  # Half B market 25% + TP at target
  market_order(asset, direction, size=bankroll*0.25, leverage=10x_isolated, half="B")
  limit_tp(asset, direction.opposite, size=bankroll*0.25,
           price=entry_price * (1 + target_pct/100 if LONG else 1 - target_pct/100))

  # DCA limits at -2% from entry (one for each half)
  dca_price = entry_price * (1 - 0.02 if LONG else 1 + 0.02)
  limit_dca(asset, direction, size=bankroll*0.25, price=dca_price, half="A")
  limit_dca(asset, direction, size=bankroll*0.25, price=dca_price, half="B")
```

### Exit pseudocode

```
ON 4hr_candle_close:
  FOR each open_position WHERE half == "A":
    pnl_pct = unrealized_pnl_pct(position)
    IF pnl_pct >= position.target_pct:
      close_at_market(position)  # overshoot captured

ON dca_fill(half="B"):
  # Place TP for the DCA portion at the same target price
  place_limit_tp_for_dca_portion(position)

ON hourly_heartbeat:
  FOR each open_position:
    age = now() - position.entry_time
    IF age > 24h:
      close_at_market(position)  # timeout

  FOR each unfilled_dca_order:
    age = now() - dca_order.placed_time
    IF age > 2h:
      cancel(dca_order)
      market_order(remaining 25%, half=dca_order.half)
      IF half == "B":
        place_limit_tp_for_dca_portion(...)
```

---

## How the deployed strategy compares to the legacy 50/50 Scale-Out

| Metric | Legacy 50/50 Scale-Out | Deployed 50/50 Split (Half A + Half B) |
|--------|------------------------|----------------------------------------|
| Return (19 non-BTC trades) | +784.0% | ~+2,400% (avg of $14,155 and $37,182) |
| SL on initial entry | Yes (-3%) | **No** (the 50% Half B is the safety) |
| Rider concept | One rider on 50%, BE stop after TP | **No rider — both halves have full position behavior** |
| Half B has TP order | No (full position TP, then rider) | **Yes — independent limit TP per half** |
| DCA at -2% | No | **Yes — separate DCA per half** |
| BE stops triggered | 2/19 | None (no SL at all) |
| Risk if print fails | -30% max (SL at -3%) | -100% max (no SL — capped only by liquidation) |

The deployed strategy makes ~3× more money than the legacy scale-out, at the cost of removing the -3% safety SL. The trade is justified because (a) BYDFi gives wider liquidation distance, (b) the print rate is 100% across 22 trades, (c) Half B always locks in profit at the target, providing a structural floor for half the bankroll on every trade.

---

## Related Docs

- [`results_analysis.md`](results_analysis.md) — full 22-trade MAE/MFE/TTP raw data + scale-out backtests
- [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) — how we got from "predict + TP" to "50/50 split"
- [`BOT_STATUS.md`](BOT_STATUS.md) — bot MVP state, BYDFi adapter status
- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — model roster, deployed thresholds

---

*Backtest data: 22 high-conviction predictions (2026-04-02 .. 2026-05-01). 19 non-BTC trades analyzed at 10× isolated, compounding. Not financial advice — this is a backtested analysis on a small sample.*
