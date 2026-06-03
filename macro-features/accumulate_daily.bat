@echo off
REM Daily CoinGecko snapshot — add to Windows Task Scheduler (e.g. run at 00:05 daily).
cd /d "%~dp0"
".venv\Scripts\python.exe" src\accumulate_coingecko_daily.py
