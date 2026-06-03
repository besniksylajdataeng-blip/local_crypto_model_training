# Server Resource Needs — VPS + Supabase Capacity Planning (8 Pipelines)

> **Doc refresh:** 2026-05-08 (initial) · **2026-05-09 (ZEC promoted, scope bumped to 8 pipelines)** · **Scope:** Hostinger KVM 2 (web + inference) and Supabase (data) capacity, projected for 8 model pipelines (5 LIVE + FIL/SNX/CHZ/ZEC deploying this week) plus the BYDFi trading bot.
> **Related docs:** [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) · [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) · [`BOT_STATUS.md`](BOT_STATUS.md)

---

## Hostinger KVM 2 — Current Server

### Specs

| Spec | Value | Cost |
|------|-------|------|
| CPU | 2 vCPU | — |
| RAM | 8 GB | — |
| Disk | 100 GB NVMe | — |
| Bandwidth | 8 TB/mo | — |
| OS | Ubuntu 24.04 LTS | — |
| Location | US — Boston | — |
| IP | YOUR_VPS_IP | — |
| Plan | KVM 2 | **$8.99/mo** ($14.99 on renewal) |

### Current Workload (5 LIVE pipelines + web app)

| Service | RAM | CPU | Frequency |
|---------|-----|-----|-----------|
| `cryptoinnovatelabs.com` (Next.js + PM2) | ~500 MB - 1 GB | ~1-5% | Always on |
| BTC prediction cron | ~150 MB peak | <1 sec burst | 6×/day (every 4hr) |
| ETH prediction cron (2-model A/B) | ~200 MB peak | <1 sec burst | 6×/day |
| SOL prediction cron | ~150 MB peak | <1 sec burst | 6×/day |
| DOT prediction cron | ~150 MB peak | <1 sec burst | 6×/day |
| POL prediction cron | ~150 MB peak | <1 sec burst | 6×/day |
| 5× backfill_*_1hr crons | ~50 MB peak each | <1 sec each | 24×/day each |
| 5× enrich_*_predictions crons | ~50 MB peak each | <1 sec each | 24×/day each |
| **Total baseline** | **~1.1-1.4 GB** | **~1-5%** | — |

Current usage: **CPU ~1%, RAM ~14% (~1.1 GB)** — basically idle.

---

## Projected Workload — 8 Pipelines + Bot

After deploying FIL, SNX, CHZ, ZEC, plus the BYDFi trading bot, expected steady-state:

| Service | RAM | CPU | Frequency |
|---------|-----|-----|-----------|
| Web app | ~500 MB - 1 GB | ~1-5% | Always on |
| **8× predict_* crons** (BTC, ETH, SOL, DOT, POL, FIL, SNX, CHZ, ZEC — though BTC is dashboard-only) | ~150-200 MB peak each | <1 sec burst each | 6×/day each = 54 total |
| 8× backfill_*_1hr crons | ~50 MB peak each | <1 sec each | 24×/day each = 192 total |
| 8× enrich_*_predictions crons | ~50 MB peak each | <1 sec each | 24×/day each = 192 total |
| **BYDFi trading bot (always-on)** | **~200-400 MB steady** | **~2-5% steady** (5-min poll + hourly heartbeat + 4hr candle check) | Always on |
| **Projected total baseline** | **~1.6-2.2 GB** (~28%) | **~3-11%** | — |

**Headroom after expansion: ~5.8 GB RAM, ~89% CPU.** KVM 2 is still massively over-provisioned. No upgrade needed.

### When the bot is actively trading

During an active position:
- Bot makes 1-2 BYDFi REST calls per minute (mark price polling for MAE/MFE tracking)
- Hourly heartbeat: position state check, log to `bot_balance_snapshots`
- Every 4hr candle close (00/04/08/12/16/20 UTC): exit eval for Half A
- Negligible incremental load — bot at ~5-10% CPU when actively managing positions, idle otherwise

---

## VPS Upgrade Triggers (None Hit)

Upgrade only if **any one** of these is sustained:
- RAM consistently above **70%** (~5.5 GB used)
- CPU consistently above **60%** during normal traffic
- API response times creeping above **500ms**
- Disk above **70 GB** used
- Bot trading latency to BYDFi consistently above 200ms (network bottleneck)

**Upgrade path:**

| Plan | vCPU | RAM | Disk | Price | Good For |
|------|------|-----|------|-------|----------|
| **KVM 2 (current)** | 2 | 8 GB | 100 GB | $8.99/mo | 8 pipelines + bot + ~100 web users |
| KVM 4 | 4 | 16 GB | 200 GB | ~$15-20/mo | 15+ pipelines + multiple bots + ~500 users |
| KVM 8 | 8 | 32 GB | 400 GB | ~$30-40/mo | Anything we'd realistically need |

### Optimization before upgrading (free)

Each can 2-5× capacity without spending more:
1. **Cloudflare CDN (free tier)** — offload static assets, reduces server load 50-80%
2. **Gzip/Brotli compression**
3. **Cache Supabase responses** (predictions only change every 4hr — cache for 4hr; in-memory or Redis)
4. **PM2 cluster mode** — 2 workers matches 2 vCPU
5. **Connection pooling** — Supabase pooler (free)

---

## Supabase — Free Tier Status

### Current state (refreshed 2026-05-08, projecting forward)

| Spec | Value | Notes |
|------|-------|-------|
| **Compute tier** | **NANO** ($0/hour) | Free tier — lowest available |
| **Postgres memory** | Up to **0.5 GB** (512 MB) | Shared CPU |
| **Disk provisioned** | 8 GB | Free tier includes 1 GB of disk for gp3 |
| **Disk used** | ~0.4 GB (estimated, was 0.31 GB at 1-pipeline mark) | Database + WAL + System |
| **Compute upgrades** | Requires Pro plan ($25/mo) | Cannot change compute size on free tier |

### Projected database size with 8 prediction pipelines + bot tables

| Table family | Rows added per day | Bytes/row | Daily growth | Annual growth |
|--------------|--------------------|-----------|--------------|---------------|
| `*_candles_1hr` × 8 (1hr backfills) | 8 × 24 = 192 rows | ~190 B | ~36 KB | ~13 MB/yr |
| `*_predictions` × 8 (every 4hr; ETH = 2 rows/run) | 9 × 6 = 54 rows | ~500 B | ~27 KB | ~10 MB/yr |
| `bot_signals` (from BYDFi bot) | ~6/day | ~300 B | ~1.8 KB | ~0.6 MB/yr |
| `bot_orders` | ~24/day (4 entry + ~5 cancels + exits per signal) | ~400 B | ~10 KB | ~4 MB/yr |
| `bot_trades` | ~6/day (one per half × signal) | ~1 KB | ~6 KB | ~2 MB/yr |
| `bot_balance_snapshots` | 24/day (hourly) + per-trade | ~250 B | ~7 KB | ~2.5 MB/yr |
| `bot_events` | ~55/day | ~500 B | ~28 KB | ~10 MB/yr |
| **Total per year** | — | — | **~115 KB/day** | **~42 MB/yr** |

**Combined with the existing ~30 MB candle history**, total DB size after 1 year of 8 pipelines + bot = **~75-85 MB**, well below the 500 MB free-tier limit.

**Verdict: Stay on free tier indefinitely.** Even at 8 pipelines + bot, free tier covers ~5-6 years of data accumulation.

---

## What Would Push Us to Paid Supabase?

| Scenario | What hits the limit | Likely when | Fix |
|----------|---------------------|-------------|-----|
| 100+ concurrent web users making real-time queries | Connection limit (60 direct) | If we get popular | Switch to Supabase pooler (free) or Pro ($25/mo) |
| Heavy real-time WebSocket subscriptions | 200 concurrent realtime connections | If dashboard adds live updates with many viewers | Pro ($25/mo) |
| Bot writes burst | NANO compute (512 MB / shared CPU) | Unlikely — bot writes are tiny | Pro + Micro ($35/mo) |
| Database size > 500 MB | Disk limit | **6+ years** at current growth | Pro plan (8 GB) |
| Want automated backups | Feature not on free | When trading goes live with real money | **Pro plan ($25/mo) — recommended once bot is live** |
| API rate limiting | Throttles at 1000+ req/min | Won't happen at our scale | Pro plan ($25/mo) |

### Recommendation: upgrade to Supabase Pro when the bot goes live

When real money is at stake on BYDFi via the bot, **daily backups** become very important. The free tier has no backups — if anything corrupts a `bot_trades` row or someone accidentally drops a table, recovery requires re-fetching from Kraken (candles) and rebuilding state from BYDFi position queries (much harder).

**Trigger:** the day the bot moves from paper-trade to live-trade.

---

## Pro vs Free Comparison (preserved for reference)

| Feature | Free (current) | Pro ($25/mo) | Overage on Pro |
|---------|---------------|-------------|----------------|
| Monthly Active Users | 50,000 | 100,000 | $0.00325/MAU |
| Database size | 500 MB, shared CPU, 500 MB RAM | 8 GB | $0.125/GB |
| Egress | 5 GB | 250 GB | $0.09/GB |
| Cached egress | 5 GB | 250 GB | $0.03/GB |
| File storage | 1 GB | 100 GB | $0.021/GB |
| API requests | Unlimited | Unlimited | — |
| Backups | None | **Daily, 7-day retention** | — |
| Log retention | None | 7 days | — |
| Project pausing | After 1 week inactivity | Never | — |
| Active projects | 2 | Unlimited | — |
| Support | Community | Email | — |

**Pro does NOT upgrade compute.** Pro at $25/mo gives you everything in the table above but the same NANO compute (shared CPU, 512 MB RAM) as free. To get more CPU/RAM you pay extra:

| Compute Tier | Memory | CPU | Extra $/mo on top of Pro |
|--------------|--------|-----|--------------------------|
| NANO (default) | 0.5 GB | Shared | $0 |
| Micro | 1 GB | 2-core ARM | ~$10/mo |
| Small | 2 GB | 2-core ARM | ~$15/mo |
| Medium | 4 GB | 2-core ARM | ~$60/mo |
| Large | 8 GB | 2-core ARM | ~$110/mo |

So Pro is **per project, $25/mo flat** for 8 GB / backups / no pausing. First meaningful compute bump = Pro + Micro = $35/mo.

---

## Total Monthly Cost — Projected at 8 Pipelines + Bot

### Current stack (today, free Supabase)

| Service | Plan | Cost | Purpose |
|---------|------|------|---------|
| Hostinger KVM 2 | VPS | $8.99/mo | Web app + 5 prediction pipelines + bot (when live) |
| Supabase | Free (NANO) | $0 | Database + API |
| Kraken API | Free | $0 | Market data (1hr candles + perps for bot if BYDFi has issues) |
| BYDFi API | Free (per-trade fees apply at 0.04% maker) | — | Trade execution |
| **Total** | | **$8.99/mo** | |

### Recommended stack once bot trades live with real money

| Service | Plan | Cost | Purpose |
|---------|------|------|---------|
| Hostinger KVM 2 | VPS | $8.99/mo | Same |
| **Supabase** | **Pro (NANO compute)** | **$25/mo** | + daily backups, 7-day log retention |
| Kraken API | Free | $0 | Market data |
| BYDFi API | Free | — | Trade execution |
| **Total** | | **$33.99/mo** | |

### Future scale scenario (unlikely soon)

| Trigger | Upgrade | Added cost |
|---------|---------|-----------|
| 100+ concurrent web users (connections) | Supabase Pro pooler | already in Pro |
| 200+ concurrent web users (server) | Hostinger KVM 4 | +$6-11/mo |
| Postgres too slow | Supabase Pro + Micro compute | +$10/mo |
| Multiple bot strategies running | No infra change | $0 |

---

## The Prediction Cron — Per-Pipeline Resource Footprint

```
Every 4 hours per asset:
  1. Fetch ~250 1hr candles from Kraken          → ~50ms,  ~5 KB network
  2. Resample to 4hr (250 → ~62 4hr bars)         → ~10ms
  3. Build 75 features                            → ~100ms, ~50 MB RAM
  4. Load XGBoost model (5-50 MB .json)           → ~50ms, ~50 MB RAM
  5. model.predict() on 1 row                     → ~1ms,   negligible
  6. Write 1 row to Supabase                      → ~100ms, ~1 KB network
  7. Process exits, RAM freed                     → total: <1 sec wall time
```

**Total daily resource per pipeline:**
- CPU: ~6 seconds/day (6 runs × <1 sec each)
- RAM: ~150-200 MB peak, only during the <1 sec execution, then freed
- Network: ~12 KB/day
- Disk: ~0 (logs only, trivial)

**With 8 pipelines = 48 seconds/day of CPU + ~60 MB/day of disk for logs.** Invisible.

---

## Bot Resource Footprint (always-on systemd service)

The BYDFi trading bot runs continuously as a Python process via systemd. Estimated steady-state load:

| Operation | Frequency | RAM impact | CPU impact |
|-----------|-----------|------------|-----------|
| Signal poller (Supabase query) | every 5 min | ~10 MB transient | <1% |
| Position tracker (BYDFi REST) | every 1 min when positions open | ~10 MB transient | <1% |
| Hourly heartbeat | 1×/hr | ~10 MB transient | <1% |
| 4hr candle close eval | 6×/day | ~10 MB transient | <1% |
| Telegram notifier | on event | ~5 MB transient | negligible |
| State JSON load/save | every state change | ~5 MB transient | negligible |
| **Steady idle baseline** | always | **~150-200 MB resident** | **~1-2%** |
| **Steady active (1+ position open)** | always | **~200-300 MB resident** | **~3-5%** |

Plenty of room on KVM 2.

---

## Why Supabase vs Self-Hosted Postgres on the VPS

**Decision: keep Supabase.** Even at 8 pipelines + bot:

| Feature | Supabase (built-in) | Self-Hosted on KVM 2 |
|---------|---------------------|----------------------|
| REST API from tables | PostgREST — automatic, zero code | Build/deploy yourself |
| Authentication | GoTrue — built-in JWT auth | Add Passport / Auth0 / custom |
| Real-time subscriptions | WebSocket layer | Add Socket.io |
| Connection pooling | PgBouncer built-in | Configure PgBouncer manually |
| Dashboard / monitoring | Web UI with charts | Set up Grafana |
| Security patches | Auto-managed | Run `apt upgrade` and monitor CVEs |
| Backups (Pro) | One click | Set up `pg_dump` cron scripts |
| SSL/TLS | Automatic | Configure and renew certs |

**Real cost comparison:**

| Path | Monthly Cost | DevOps Time | Risk |
|------|-------------|-------------|------|
| Supabase Free (current) | $0 | Zero | Low (managed) |
| **Supabase Pro (when bot live)** | **$25/mo** | **Zero** | **Low (managed) + backups** |
| Self-hosted on KVM 2 | $0 extra | ~8-16 hours setup + ongoing maintenance | Higher (you own everything) |

**Self-hosting only makes sense if Supabase Pro hits $60+/mo.** That won't happen soon at our scale.

---

## Summary

| Question | Answer |
|----------|--------|
| Can KVM 2 handle 8 pipelines + bot + dashboard? | **Yes, easily.** Projected ~28% RAM, ~6-11% CPU. |
| When upgrade the VPS? | Not for this project's foreseeable scale. KVM 4 only if web traffic explodes (200+ concurrent). |
| Supabase compute tier? | **NANO** (free) — adequate for 8 pipelines + bot indefinitely. |
| Recommend Pro when? | **The day the bot trades live with real money** — daily backups become important. $25/mo. |
| Self-host Postgres? | **No.** Supabase gives REST API + auth + real-time + pooling for $0-$25/mo. Not worth replicating. |
| Total monthly cost (today) | **$8.99/mo** (just KVM 2). |
| Total monthly cost (bot live) | **~$33.99/mo** (KVM 2 + Supabase Pro for backups). |

---

## Related Docs

- [`LOCAL_TRAINING_STATUS.md`](LOCAL_TRAINING_STATUS.md) — model roster + cron schedule
- [`DEPLOYMENT_CHECKLIST.md`](DEPLOYMENT_CHECKLIST.md) — adds 4 new pipelines (FIL/SNX/CHZ/ZEC) this week
- [`BOT_STATUS.md`](BOT_STATUS.md) — bot state and BYDFi adapter
