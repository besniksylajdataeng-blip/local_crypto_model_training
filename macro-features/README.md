# macro-features

R&D workspace for **longer-horizon (1D+)** models that use **macro, on-chain, sentiment, and market-structure** style inputs. This repo folder is intentionally **not** the live 4h technical pipeline.

## What this is

- Standalone fetch utilities for **free** sources: **FRED**, **Yahoo Finance (yfinance)**, **CoinGecko** (public rolling window), **Alternative.me Fear & Greed**.
- **Glassnode** is intentionally **not** integrated here (API is a paid add-on on their Professional plan; not a viable free tier for this R&D track).
- Possible **future** free on-chain additions (not implemented yet): Blockchain.com (no key), Etherscan (free tier key), CryptoQuant (free tier), etc.
- Raw downloads under `data/raw/` (gitignored patterns; keep secrets out of git).
- A master test script (`src/test_all_sources.py`) to verify connectivity and row counts.
- A starter notebook (`notebooks/explore_data.ipynb`) for quick EDA after fetches.

## What this is not

- **Not** `btc-model/`: no shared code, imports, or paths with the production 4h XGBoost pipeline.
- **Not** the 75-feature technical stack (RSI, MACD, Bollinger, etc.). That pipeline stays untouched.
- **Not** training or deployment code for this phase — data plumbing and exploration only.

## Setup (isolated environment)

Use a **virtual environment inside this folder** (do not install into the `btc-model` env):

```powershell
cd macro-features
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Notebooks on Windows

Core `requirements.txt` avoids the heavy `jupyter` metapackage: it can error on Windows when **Long Path** support is off (deep paths under `.venv\\share\\jupyter\\...`). To run `notebooks/explore_data.ipynb`, either enable long paths (see [pip hint](https://pip.pypa.io/warnings/enable-long-paths)) **or** install a lighter stack after the core deps:

```powershell
pip install notebook ipykernel
```

Copy `.env.example` to `.env` and add keys where needed. Never commit `.env`.

## Run fetches / tests

```powershell
cd macro-features
.\.venv\Scripts\Activate.ps1
python src/test_all_sources.py
```

Individual modules can be run directly, e.g. `python src/fetch_yfinance.py`.

## EDA notebook

After `data/raw/` is populated, install notebook support if needed (`pip install notebook ipykernel`), then open `notebooks/explore_data.ipynb` from this folder as the Jupyter root. Or execute headlessly:

```powershell
$env:JUPYTER_PATH = (Resolve-Path .\.venv\share\jupyter).Path
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute notebooks\explore_data.ipynb --output explore_data.ipynb
```

(`ipykernel` is installed in the venv; `JUPYTER_PATH` points nbconvert at the venv kernelspec on Windows.)

## CoinGecko daily accumulator

Public CoinGecko history is limited to a trailing window; `src/accumulate_coingecko_daily.py` appends **one row per UTC calendar day** to `data/accumulated/coingecko_daily.csv` (skips if that date already exists).

Run manually:

```powershell
cd macro-features
.\.venv\Scripts\python.exe src\accumulate_coingecko_daily.py
```

### Windows Task Scheduler (manual setup)

1. Open **Task Scheduler** → **Create Task** (not Basic Task if you want fine control).
2. **General:** name e.g. `macro-features CoinGecko daily`.
3. **Triggers:** Daily, start at **00:05** (or after midnight UTC if you prefer), enabled.
4. **Actions:** Start a program → Program/script: `C:\Windows\System32\cmd.exe`  
   Add arguments: `/c "macro-features\accumulate_daily.bat"`
5. **Conditions / Settings:** allow wake if needed; stop if runs longer than a few minutes.

Alternatively set **Program/script** to the batch file directly if your environment allows. The repo includes `accumulate_daily.bat` which `cd`s into `macro-features` and runs the venv Python script.

## Yahoo Finance file names

Ticker symbols with `^`, `=`, or `.` are sanitized in filenames (e.g. `^GSPC` -> `yfinance_GSPC.csv`). See each script’s printout for the exact path.

## API keys (optional vs required)

- **FRED**: key required for FRED series — https://fred.stlouisfed.org/docs/api/api_key.html
- **yfinance, CoinGecko (as used), Fear & Greed**: no key for the calls in this phase

## Rate limits and CoinGecko history window

- CoinGecko: sleeps between calls to reduce **HTTP 429** bursts.
- CoinGecko **public** `/coins/*/market_chart` with `days=max` is **not** usable for long history: the API returns **error 10012** (HTTP 401) unless the requested window lies in the **trailing ~365 days** from the time of the request. The fetcher uses `/market_chart/range` on that allowed window, so CSVs contain roughly one year of daily points unless you add a paid API key later.
