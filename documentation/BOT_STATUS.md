# Bot Status — Trading Bot State + BYDFi Migration

> **Doc refresh:** 2026-05-08 · **Bot status:** MVP framework complete, **NOT YET LIVE.** Pending BYDFi adapter wiring + CIL Cursor integration for systemd deployment.
> **Related docs:** [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) · [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) · [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md)

---

## Snapshot

| Component | Status | Notes |
|-----------|--------|-------|
| **Repo** | `hyperliquid-bot/` (will be renamed `bydfi-bot/` or kept as `crypto-trading-bot/`) | Standalone Python project |
| **Original SDK** | `hyperliquid-python-sdk` integrated | Connection, balance, market/limit orders, position queries all working |
| **Target exchange** | **BYDFi** | Wider liquidation distance at 10× isolated (~9.2% vs HL's ~5%) |
| **Strategy implemented** | 50/50 Split (Half A + Half B) | See [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) |
| **DCA fill → Half B TP placement bug** | **FIXED via `reconciliation.py`** | Tracks DCA fills, places target TP on the new portion |
| **Live status** | **Not yet live** | Compiles clean, all unit tests pass, ready for paper-trade dry run |
| **Next blocker** | BYDFi REST/WebSocket adapter | Replace HL `Info` and `Exchange` calls with BYDFi equivalents |
| **Final blocker** | CIL Cursor systemd integration | Wire `bydfi-bot/` into `/var/www/crypto-innovate-labs/`, create systemd service |

---

## What's Built (Compiles Clean, Unit-Tested)

| Module | File | Purpose | Status |
|--------|------|---------|--------|
| **Signal poller** | `signal_poller.py` | Polls Supabase every 5 min for new `is_high_conviction = TRUE` rows across all asset prediction tables; writes `bot_signals` row | DONE |
| **Order manager** | `order_manager.py` | Places/cancels/tracks all orders; HyperLiquid `Exchange.market_open()` and `.order()` wired in. **Needs BYDFi adapter.** | DONE for HL, **TODO for BYDFi** |
| **Position tracker** | `position_tracker.py` | Tracks open positions per signal: which half, DCA status, MAE/MFE running min/max | DONE |
| **Heartbeat (hourly)** | `heartbeat.py` | DCA timeout (2hr cancel + market enter), position timeout (24hr close), MAE/MFE update, balance snapshot | DONE |
| **Candle close checker** | `candle_checker.py` | Runs at 00/04/08/12/16/20 UTC; evaluates Half A overshoot exit | DONE |
| **Reconciliation** | `reconciliation.py` | Periodic state-sync between local position tracker and exchange; **handles DCA fill → Half B target TP placement** | **FIXED — was the v1 bug** |
| **Telegram notifier** | `notifier.py` | Sends per-event alerts (signal, entry, DCA fill, TP fill, overshoot exit, timeout, error) | DONE |
| **State persistence** | `state.py` | JSON state save/load so bot survives restarts | DONE |
| **Kill switches** | `kill_switch.py` | Auto-stop on liquidation, MAE > -7%, print rate < 87% | DONE |
| **DB layer** | `db.py` | Supabase insert/update helpers for `bot_signals`, `bot_orders`, `bot_trades`, `bot_balance_snapshots`, `bot_events` | DONE |
| **Config** | `config.py` | Asset whitelist, leverage, DCA%, timeouts, Supabase + Telegram credentials | DONE |
| **Entrypoint** | `main.py` | APScheduler loop wiring all of the above | DONE |
| **Setup tables** | `setup_tables.sql` + `setup_tables.py` | Bootstrap all `bot_*` tables in Supabase | DONE |

---

## Supabase Bot Tables (created via `setup_tables.sql`)

| Table | Purpose |
|-------|---------|
| `bot_signals` | Every signal detected (whether acted on or skipped — `acted_on`, `skip_reason` columns) |
| `bot_orders` | Every order placed/filled/cancelled — exchange `order_id`, status, fill price, error |
| `bot_trades` | One row per (signal × half) — entry/exit/P&L/MAE/MFE/TTP — populated on entry, UPDATEd on exit |
| `bot_balance_snapshots` | Hourly + per-trade balance + unrealized P/L + cumulative trades + running print rate |
| `bot_events` | General event log — bot start/stop/error/kill-switch/timeout/heartbeat |

Schema intentionally mirrors what's needed for a "30-day P&L review" dashboard panel.

---

## What's Pending

### Critical (before going live)

1. **BYDFi exchange adapter** in `order_manager.py`:
   - Replace HL `Info(base_url)` with BYDFi REST client (BYDFi has REST + WebSocket; pick a Python wrapper or write a thin one)
   - Replace HL `Exchange(wallet, base_url, account_address)` with BYDFi auth pattern (API key + secret + optional passphrase, depending on BYDFi's requirement)
   - Map order types: `market_open` → BYDFi market order; `order(...)` for limits → BYDFi limit order; `update_leverage(...)` → BYDFi position-mode + leverage settings
   - Map position queries: HL `info.user_state(account_address)` returns positions / margin / unrealized P/L → equivalent BYDFi endpoint (`/v3/account/positions` or similar)
   - Test with very small position sizes ($10 notional) before scaling
2. **Perp pair availability check:** confirm BYDFi has perps for **ETH, SOL, DOT, POL, FIL, SNX, CHZ, ZEC**. If any are missing, set `enabled_for_trading: false` in config and leave the prediction pipeline running for backtesting. (ZEC perps may be lower-liquidity than the others — verify orderbook depth before enabling.)
3. **Paper-trade dry run:** point the bot at BYDFi testnet (or run with `DRY_RUN=true` flag that logs intended orders without placing them) for 1-2 weeks of live signals. Validate end-to-end:
   - Signal poller correctly detects new HC predictions
   - Order manager places the right 4 orders per signal (Half A market + Half B market+TP + Half A DCA + Half B DCA)
   - Position tracker updates correctly on DCA fills
   - Reconciliation places Half B target TP on DCA fill
   - Candle checker triggers Half A exit when P/L >= target_pct
   - Heartbeat handles 2hr DCA cancel + 24hr position timeout
   - Telegram fires on every event
   - All `bot_*` tables get the right rows
4. **CIL Cursor handoff:** the bot lives in its own repo today. To go live on the VPS, we need to:
   - Copy `bydfi-bot/` into `/var/www/crypto-innovate-labs/` (or sibling directory)
   - Set environment variables in `/etc/environment`: `BYDFI_API_KEY`, `BYDFI_API_SECRET`, `BYDFI_API_PASSPHRASE` (if needed), `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
   - Create systemd service `bydfi-bot.service` for auto-restart on crash
   - `systemctl enable bydfi-bot && systemctl start bydfi-bot`
   - Wire bot status to CIL dashboard (read from `bot_balance_snapshots` and `bot_trades`)

### Nice-to-have (not blocking live)

5. **Asset whitelist sync:** make `config.py` read tradeable assets from Supabase (or the dashboard config) so adding a new asset doesn't require a bot redeploy
6. **Manual override flag:** simple PAUSE flag in config (or env var) to halt new entries while letting existing positions resolve naturally
7. **Web dashboard panel:** show live P&L, open positions, last 24hr signals, kill-switch state on `cryptoinnovatelabs.com/bot`
8. **Backup notifier:** secondary alert channel (email, SMS) for critical events
9. **Position-size-vs-bankroll cap:** circuit breaker if a single signal would commit > 50% of bankroll (shouldn't happen with the current design, but defensive)

---

## File Structure (current)

```
hyperliquid-bot/                          (will rename to bydfi-bot/)
├── docs/
│   ├── ARCHITECTURE.md
│   ├── CHANGELOG.md
│   ├── HANDOFF.md                        (handoff doc for CIL Cursor)
│   └── SETUP.md
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
│
├── config.py                              (asset whitelist, leverage, timeouts)
├── main.py                                (APScheduler entrypoint)
├── signal_poller.py                       (Supabase polling)
├── order_manager.py                       (TODO: BYDFi adapter)
├── position_tracker.py                    (state per (signal, half))
├── heartbeat.py                           (hourly checks)
├── candle_checker.py                      (4hr candle close)
├── reconciliation.py                      (DCA-fill → TP placement; FIXED)
├── notifier.py                            (Telegram)
├── state.py                               (JSON persistence)
├── kill_switch.py                         (safety stops)
├── db.py                                  (Supabase helpers)
├── utils.py                               (price calc, logging)
├── setup_tables.sql                       (CREATE TABLE for bot_*)
├── setup_tables.py                        (run setup_tables.sql)
│
├── balance_snapshot.txt                   (last balance check)
├── check_connection.py                    (initial HL connection test)
├── close_selected_position.py             (manual close utility)
├── config_check.py                        (env var validator)
├── creds.txt                              (gitignored — local credentials store)
├── list_open_positions.py                 (manual list utility)
├── live_hype_test_order.py                (HL test order; archive after BYDFi swap)
├── live_hype_test_order_log.txt
├── open_positions_snapshot.json
├── open_positions_snapshot.txt
└── save_balance_snapshot.py
```

---

## Architecture (target — once BYDFi adapter lands)

```
LIVE PREDICTION PIPELINE (already running on VPS)
  predict_eth.py / sol / dot / matic / fil / snx / chz
  -> {asset}_predictions in Supabase
        |
        | is_high_conviction = TRUE
        v
BYDFI BOT (systemd service on VPS, target state)
  signal_poller (every 5min) -> reads Supabase
        v
  detect new HC signal
        v
  order_manager.place_orders(signal):  (4 orders per signal)
        |
        |- Half A market entry  (25% bankroll, leverage=10x)
        |- Half B market entry  (25% bankroll, leverage=10x) + limit TP at target
        |- Half A DCA limit     (25% at -2%)
        |- Half B DCA limit     (25% at -2%)
        v
  position_tracker.add(signal, halves)
        v
  loop:
    every 5min   signal_poller.tick()      -> check for new signals
    every 1hr    heartbeat.tick()           -> DCA timeout, position timeout, MAE/MFE
    every 4hr    candle_checker.tick()      -> evaluate Half A exit
    on event     reconciliation.tick()      -> DCA fill -> place Half B target TP
    on event     notifier.send(...)         -> Telegram alert
    on critical  kill_switch.evaluate(...)  -> auto-stop if liquidation/MAE/print-rate breach
        |
        v
  EXCHANGE: BYDFi
    BYDFi REST (orders / position / balance)
    BYDFi WebSocket (mark price stream — for MAE/MFE running update)
        |
        v
  STATE WRITES:
    Supabase {bot_signals, bot_orders, bot_trades, bot_balance_snapshots, bot_events}
    JSON state.json  (resumable on restart)
    Telegram notifications
        |
        v
  DASHBOARD (cryptoinnovatelabs.com/bot)  -- to be built
    Live open positions, last 24hr signals, P&L, kill-switch state
```

---

## Known Issues + Resolutions

### Issue 1: DCA fill didn't trigger Half B target TP placement

**Symptom:** When a DCA limit filled (price dipped 2%), only Half A added the new portion to its riding position. Half B's DCA portion was added to the position size but no new limit-sell-at-target was placed for it.

**Root cause:** The original order placement assumed both halves' DCA orders would be reconciled by simply tracking `position_size`. But Half B requires a *new exit order* every time its position grows.

**Fix (`reconciliation.py`):** every minute, compare local `position_tracker` state to actual exchange position. If a Half B DCA filled, `reconciliation` detects the position-size delta and places a new limit-sell-at-target for the new portion. **Verified in unit tests.**

### Issue 2 (open): BYDFi auth model unknown until adapter is written

**Status:** TBD — depends on BYDFi's actual API. HL uses `wallet + account_address` because of its API-wallet-on-behalf model. BYDFi likely uses `api_key + secret + passphrase` (a la Binance/OKX). Will be resolved during adapter implementation.

### Issue 3 (open): Telegram rate limiting

**Status:** Not seen yet, but anticipated. If we trade frequently (which we will once 8 models are live and signals fire daily), we may hit Telegram's bot-message rate limit (30 msg/sec, ~20 msg/min to a single chat). Mitigation: batch low-priority notifications (DCA fills) into 5-min digests.

---

## Asset Whitelist (target after FIL/SNX/CHZ/ZEC deploy)

```python
TRADEABLE_ASSETS = {
    "ETH": {"perp_pair": "ETH-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "SOL": {"perp_pair": "SOL-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "DOT": {"perp_pair": "DOT-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "POL": {"perp_pair": "POL-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "FIL": {"perp_pair": "FIL-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "SNX": {"perp_pair": "SNX-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "CHZ": {"perp_pair": "CHZ-USDT", "leverage": 10, "min_pred_pct": 0.50},
    "ZEC": {"perp_pair": "ZEC-USDT", "leverage": 10, "min_pred_pct": 1.13},  # threshold 1.133% means baseline already filters; floor matches
}
# BTC excluded — see COIN_SCREENING_RESULTS.md
# MKR excluded — 200t WF FRAGILE, see COIN_SCREENING_RESULTS.md
```

The `min_pred_pct` floor (`>= 0.50%`) is a defensive override — even if a model's deployed threshold is lower (e.g., CHZ is 0.576%), we still require the prediction magnitude to be at least 0.50% before trading. This guards against a future threshold-recalculation bug accidentally lowering the bar.

---

## Kill Switches (already implemented in `kill_switch.py`)

| Switch | Trigger | Action |
|--------|---------|--------|
| **Liquidation detected** | Position size drops to 0 unexpectedly mid-trade | STOP all trading, alert, switch to manual |
| **MAE warning** | Any open position hits unrealized P/L < -70% (= -7% raw at 10×) | Send Telegram alert (don't auto-close, but flag) |
| **Print rate critical** | Rolling 10-trade print rate < 87% | STOP new entries, close all open positions, alert |
| **Print rate warning** | Rolling 10-trade print rate < 90% | Pause new entries, alert (manual review required) |
| **Manual pause** | `PAUSE` env var set or `state.json::pause = true` | Skip new entries, let existing positions resolve naturally |

---

## Estimated Time-to-Live

| Phase | Effort | Dependency |
|-------|--------|-----------|
| BYDFi REST adapter (orders, positions, balance) | 1-2 days | BYDFi API credentials + sandbox access |
| BYDFi WebSocket adapter (mark price stream for MAE/MFE) | 0.5-1 day | depends on BYDFi WS docs |
| Paper-trade dry run (DRY_RUN=true) | 7-14 days observation | depends on signal frequency |
| CIL Cursor handoff: copy bot into `/var/www/`, env vars, systemd | 0.5 day | bot must compile + dry-run pass |
| Live launch (small bankroll, $100-500) | 0.5 day | all above + manual go/no-go review |
| Scale to full bankroll | After 30+ live trades validate the strategy | print rate must hold >= 90% |

**Realistic live date:** 2-3 weeks from BYDFi adapter start.

---

## Related Docs

- [`OPTIMAL_STRATEGY.md`](OPTIMAL_STRATEGY.md) — full deployed strategy spec
- [`STRATEGY_EVOLUTION.md`](STRATEGY_EVOLUTION.md) — why we landed on the 50/50 split
- [`results_analysis.md`](results_analysis.md) — backtest data the bot replays
- [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) — model deploy adds new assets to bot whitelist
- [`SERVER_RESOURCE_NEEDS.md`](SERVER_RESOURCE_NEEDS.md) — bot resource footprint on VPS (negligible)
