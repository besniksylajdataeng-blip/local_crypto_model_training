# CIL Cursor — EOS hourly candles: CryptoCompare (Kraken REST exception)

> **Purpose:** Your main candle pipeline uses **Kraken** public OHLC for recent 1h bars. That is correct for **FIL, SNX, CHZ, ZEC, FLOW, KNC** (and similar USD pairs). **Do not change Kraken for those.**
>
> **Exception:** Kraken’s REST endpoint **`GET https://api.kraken.com/0/public/OHLC?pair=EOSUSD&interval=60`** returns **`EQuery:Invalid asset pair`**. EOS therefore **must not** rely on Kraken OHLC for freshness or gap-fill.
>
> **Rule:** Use **CryptoCompare `histohour` USD** **only for EOS** wherever you would otherwise call Kraken OHLC for EOS.

---

## When to use CryptoCompare (EOS only)

- Replacing the “Kraken tip” / latest-window fetch for **`eos_candles_1hr`** (or any EOS 1h OHLC step).
- Backfilling **`eos_candles_1hr`** from **`max(time_unix) + 3600`** through your pipeline’s end timestamp (e.g. last closed UTC hour).
- Any EOS-specific “catch up to now” job.

Do **not** switch FIL/SNX/CHZ/ZEC/FLOW/KNC to CryptoCompare unless you have a separate product requirement; Kraken stays the default there.

---

## API contract (exact)

**Endpoint:**

```http
GET https://min-api.cryptocompare.com/data/v2/histohour?fsym=EOS&tsym=USD&limit=2000&toTs={unix_seconds}
```

**Parameters:**

| Param    | Value | Notes |
|----------|-------|--------|
| `fsym`   | `EOS` | Asset symbol (EOS only for this rule). |
| `tsym`   | `USD` | Quote in USD (not USDT). |
| `limit`  | `2000` | Max per call (CryptoCompare cap). |
| `toTs`   | Unix **seconds** | Hour buckets **ending at or before** this timestamp (see paging below). |

**Success shape:** `Response == "Success"` and hourly rows live at:

`payload["Data"]["Data"]` → list of objects, each with at least:

- `time` — **Unix seconds**, **open time of the 1h candle** (align with your PK `time_unix`).
- `open`, `high`, `low`, `close` — floats.
- `volumefrom` — base volume for the hour (map to your `volume`; use `0` if missing).

**Errors:** `Response == "Error"` → read `Message`; backoff / retry with jitter; respect CryptoCompare rate limits.

---

## Pagination (backward until gap covered)

You usually need candles from **`start_unix`** (first missing hour open, aligned to 3600s) through **`end_unix`** (last hour open you want, inclusive).

1. Set **`toTs = end_unix`** (integer seconds).
2. `GET` with `limit=2000`.
3. For each row, keep rows where **`start_unix <= time <= end_unix`**.
4. Let **`oldest = arr[0]["time"]`** (CryptoCompare returns **ascending** time in `Data`).
5. If **`oldest > start_unix`**, fetch older data: set **`toTs = oldest - 1`** (or `oldest - 3600`; both work if you filter by `start_unix`).
6. Stop when **`oldest <= start_unix`** or an empty `Data` array.

Optional small sleep (e.g. 80–150ms) between calls to reduce throttling.

---

## Row mapping → your Supabase schema

Target table: **`eos_candles_1hr`** (PK **`time_unix`**).

| Column        | Source |
|---------------|--------|
| `time_unix`   | `int(item["time"])` — must be hourly-aligned unix seconds. |
| `open`        | `float(item["open"])` |
| `high`        | `float(item["high"])` |
| `low`         | `float(item["low"])` |
| `close`       | `float(item["close"])` |
| `volume`      | `float(item.get("volumefrom") or 0)` |
| `trades_count`| Use **`0`** unless you have a separate trades feed (CryptoCompare hourly does not populate Kraken-style trade counts). |

Dedupe by **`time_unix`** before insert. If your pipeline uses **`ON CONFLICT (time_unix) DO NOTHING`**, that is appropriate for idempotent backfills.

Insert in **batches of 500** if you batch writes elsewhere.

---

## Integration rule in the main flow (conceptual)

```text
if asset == "eos":
    recent_1h = fetch_cryptocompare_eos_histohour(...)
else:
    recent_1h = fetch_kraken_ohlc_usd(...)   # unchanged
```

Merge/dedupe by **`time_unix`** the same way you already merge Kraken CSV history + REST tip for other assets.

---

## Sanity checks after a run

- `SELECT max(time_unix) FROM eos_candles_1hr` should be within ~1–2 hours of **UTC now** if you intentionally stop at the **last fully closed** hour.
- For post–Kraken-CSV gaps: optionally `SELECT count(*) FROM eos_candles_1hr WHERE time_unix >= 1751328000` (`1751328000` = **2025-07-01 00:00:00 UTC**) — count should match roughly **`hours from gap start through end_unix`**, modulo exchange outages.

---

## Reference implementation in this repo

`prediction_models/backfill_candle_deltas.py` implements **`fetch_cryptocompare`** and uses the **Binance → CryptoCompare → …** chain; EOS typically resolves on **CryptoCompare** when Binance is geo-blocked. You can mirror **`fetch_cryptocompare`** for EOS-only inside CIL’s main pipeline rather than calling the full chain, if you prefer a minimal dependency surface.

---

## Copy-paste one-liner for agents

**For EOS 1h OHLC only:** Call CryptoCompare  
`GET https://min-api.cryptocompare.com/data/v2/histohour?fsym=EOS&tsym=USD&limit=2000&toTs={end_unix}`, map `Data.Data[]` fields `time,open,high,low,close,volumefrom` → `time_unix,open,high,low,close,volume`, set `trades_count=0`, page backward with `toTs = oldest_time - 1` until `start_unix` is covered. Do **not** use Kraken `OHLC` for `EOSUSD`; keep Kraken for all other assets.
