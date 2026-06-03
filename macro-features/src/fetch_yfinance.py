"""
Yahoo Finance daily bars via yfinance (no API key).

Tickers: ^GSPC, ^VIX, GC=F, DX-Y.NYB
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
import yfinance as yf

from _io_util import raw_dir

START = "2020-01-01"
TICKERS = ("^GSPC", "^VIX", "GC=F", "DX-Y.NYB")


def _safe_filename(ticker: str) -> str:
    return (
        ticker.replace("^", "")
        .replace("=", "_")
        .replace(".", "_")
        .replace("-", "_")
        .replace("/", "_")
    )


def run() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ticker in TICKERS:
        slug = _safe_filename(ticker)
        row: dict[str, Any] = {
            "source": f"yfinance {ticker}",
            "needs_key": False,
            "key_present": False,
            "path": "",
            "notes": "",
        }
        try:
            df = yf.download(
                ticker,
                start=START,
                end=None,
                interval="1d",
                auto_adjust=False,
                progress=False,
                threads=False,
            )
            if df is None or df.empty:
                row["status"] = "EMPTY"
                row["records"] = 0
                row["date_start"] = ""
                row["date_end"] = ""
                row["notes"] = "no rows returned"
                out.append(row)
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df = df.copy()
                df.columns = df.columns.get_level_values(0)

            records = df.reset_index()
            # Normalize date column name
            date_col = "Date" if "Date" in records.columns else records.columns[0]
            rec_list = records.to_dict(orient="records")
            print(f"\n--- yfinance {ticker}: first 5 rows (orient=records) ---")
            print(json.dumps(rec_list[:5], default=str, indent=2))

            idx = df.index
            date_start = str(idx.min().date()) if hasattr(idx.min(), "date") else str(idx.min())
            date_end = str(idx.max().date()) if hasattr(idx.max(), "date") else str(idx.max())

            print(
                f"yfinance {ticker}: rows={len(df)} cols={list(df.columns)} "
                f"range={date_start} -> {date_end}"
            )

            path = raw_dir() / f"yfinance_{slug}.csv"
            df.to_csv(path, index=True)
            row["status"] = "OK"
            row["records"] = int(len(df))
            row["date_start"] = date_start
            row["date_end"] = date_end
            row["path"] = str(path)
            row["notes"] = f"saved {path.name}"
            out.append(row)
        except Exception as e:
            row["status"] = "ERROR"
            row["records"] = 0
            row["date_start"] = ""
            row["date_end"] = ""
            row["notes"] = repr(e)
            out.append(row)

    return out


if __name__ == "__main__":
    for r in run():
        print(r)
