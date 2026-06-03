"""
Alternative.me Crypto Fear & Greed Index (no API key).
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from typing import Any

import requests

from _io_util import raw_dir

URL = "https://api.alternative.me/fng/?limit=0&format=json"


def run() -> list[dict[str, Any]]:
    row: dict[str, Any] = {
        "source": "Fear & Greed (alternative.me)",
        "needs_key": False,
        "key_present": False,
        "path": "",
        "notes": "",
    }
    try:
        r = requests.get(URL, timeout=60)
        code = r.status_code
        body = r.json()
        print(f"\n--- Fear & Greed: HTTP {code}; first 5 data entries ---")
        data = (body or {}).get("data") or []
        print(json.dumps(data[:5], indent=2))

        if code != 200:
            row["status"] = f"HTTP_{code}"
            row["records"] = 0
            row["date_start"] = ""
            row["date_end"] = ""
            row["notes"] = json.dumps(body)[:300]
            return [row]

        # API returns newest-first; normalize to chronological order for CSV + summaries
        data = sorted(data, key=lambda x: int(x.get("timestamp", 0)))

        # Each item: value, value_classification, timestamp (unix string)
        dates: list[str] = []
        for item in data:
            ts = int(item.get("timestamp", 0))
            dates.append(datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"))

        date_start = dates[0] if dates else ""
        date_end = dates[-1] if dates else ""

        print(
            f"Fear & Greed: records={len(data)} range={date_start} -> {date_end} "
            f"keys={list(data[0].keys()) if data else []}"
        )

        path = raw_dir() / "fear_greed_index.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(
                f,
                fieldnames=["date_utc", "timestamp_unix", "value", "value_classification"],
            )
            w.writeheader()
            for item in data:
                ts = int(item.get("timestamp", 0))
                d = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
                w.writerow(
                    {
                        "date_utc": d,
                        "timestamp_unix": item.get("timestamp", ""),
                        "value": item.get("value", ""),
                        "value_classification": item.get("value_classification", ""),
                    }
                )

        row["status"] = "OK"
        row["records"] = len(data)
        row["date_start"] = date_start
        row["date_end"] = date_end
        row["path"] = str(path)
        row["notes"] = "saved fear_greed_index.csv"
        return [row]
    except Exception as e:
        row["status"] = "ERROR"
        row["records"] = 0
        row["date_start"] = ""
        row["date_end"] = ""
        row["notes"] = repr(e)
        return [row]


if __name__ == "__main__":
    for r in run():
        print(r)
