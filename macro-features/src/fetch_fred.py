"""
FRED (Federal Reserve Economic Data) series observations.

Series: DTWEXBGS, DFF, DGS10, CPIAUCSL
"""

from __future__ import annotations

import csv
import json
import os
from typing import Any

import requests
from dotenv import load_dotenv

from _io_util import project_root, raw_dir

FRED_SIGNUP = "https://fred.stlouisfed.org/docs/api/api_key.html"
FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"
SERIES_IDS = ("DTWEXBGS", "DFF", "DGS10", "CPIAUCSL")
OBS_START = "2020-01-01"


def _load_env() -> None:
    load_dotenv(project_root() / ".env")


def fetch_series(series_id: str, api_key: str) -> dict[str, Any]:
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": OBS_START,
    }
    r = requests.get(FRED_BASE, params=params, timeout=60)
    return {"status_code": r.status_code, "text": r.text, "json": r.json() if r.ok else None}


def run() -> list[dict[str, Any]]:
    _load_env()
    key = os.getenv("FRED_API_KEY", "").strip()
    out: list[dict[str, Any]] = []

    if not key:
        print(f"NEEDS API KEY: FRED - get it at {FRED_SIGNUP}")
        for sid in SERIES_IDS:
            out.append(
                {
                    "source": f"FRED {sid}",
                    "status": "SKIP_NO_KEY",
                    "records": 0,
                    "date_start": "",
                    "date_end": "",
                    "needs_key": True,
                    "key_present": False,
                    "path": "",
                    "notes": "missing FRED_API_KEY",
                }
            )
        return out

    for sid in SERIES_IDS:
        row: dict[str, Any] = {
            "source": f"FRED {sid}",
            "needs_key": True,
            "key_present": True,
            "path": "",
            "notes": "",
        }
        try:
            resp = fetch_series(sid, key)
            code = resp["status_code"]
            if code != 200:
                row["status"] = f"HTTP_{code}"
                row["records"] = 0
                row["date_start"] = ""
                row["date_end"] = ""
                row["notes"] = (resp.get("text") or "")[:200]
                out.append(row)
                continue

            data = resp["json"] or {}
            obs = data.get("observations") or []
            print(f"\n--- FRED {sid}: raw JSON (first 5 observations) ---")
            print(json.dumps(obs[:5], indent=2))

            dates = [o.get("date") for o in obs if o.get("date")]
            vals = [o.get("value") for o in obs]
            # FRED uses "." for missing
            n_valid = sum(1 for v in vals if v not in (None, ".", ""))

            print(
                f"FRED {sid}: records={len(obs)} valid_values~={n_valid} "
                f"date_range={dates[0] if dates else 'n/a'} -> {dates[-1] if dates else 'n/a'}"
            )
            print(f"Columns in API payload keys: {list(obs[0].keys()) if obs else []}")

            path = raw_dir() / f"fred_{sid}.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["date", "value", "realtime_start", "realtime_end"])
                w.writeheader()
                for o in obs:
                    w.writerow(
                        {
                            "date": o.get("date", ""),
                            "value": o.get("value", ""),
                            "realtime_start": o.get("realtime_start", ""),
                            "realtime_end": o.get("realtime_end", ""),
                        }
                    )
            row["status"] = "OK"
            row["records"] = len(obs)
            row["date_start"] = dates[0] if dates else ""
            row["date_end"] = dates[-1] if dates else ""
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
