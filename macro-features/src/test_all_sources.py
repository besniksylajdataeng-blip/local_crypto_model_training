"""
Run all macro-features fetchers in sequence, log errors, print ASCII summary.

Run from project root:
  python src/test_all_sources.py
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

# Ensure `src/` is importable when executed as a script
_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from dotenv import load_dotenv

from _io_util import project_root, raw_dir

import fetch_coingecko  # noqa: E402
import fetch_fear_greed  # noqa: E402
import fetch_fred  # noqa: E402
import fetch_yfinance  # noqa: E402


def _status_symbol(status: str) -> str:
    s = status.upper()
    if s.startswith("OK") or s == "PROBE_OK":
        return "[OK]"
    if "SKIP" in s or "NO_KEY" in s:
        return "[SKIP]"
    if s.startswith("HTTP_403"):
        return "[403]"
    if s.startswith("HTTP_429") or "RATE" in s:
        return "[429]"
    if "ERROR" in s or s.startswith("HTTP_"):
        return "[ERR]"
    if s == "EMPTY":
        return "[EMPTY]"
    return "[--]"


def _disk_usage_raw() -> tuple[int, int]:
    d = raw_dir()
    n = 0
    total = 0
    for p in d.glob("*"):
        if p.is_file() and p.suffix.lower() in (".csv", ".json"):
            total += p.stat().st_size
            n += 1
    return n, total


def main() -> None:
    load_dotenv(project_root() / ".env")
    raw_dir()

    rows: list[dict] = []
    errors: list[tuple[str, str]] = []

    steps = [
        ("fetch_fred", fetch_fred.run),
        ("fetch_yfinance", fetch_yfinance.run),
        ("fetch_coingecko", fetch_coingecko.run),
        ("fetch_fear_greed", fetch_fear_greed.run),
    ]

    for name, fn in steps:
        print(f"\n========== Running {name} ==========")
        try:
            part = fn()
            rows.extend(part)
        except Exception:
            msg = traceback.format_exc()
            errors.append((name, msg))
            print(msg)

    print("\n========== SUMMARY ==========")
    hdr = f"{'Source':<44} {'St':<6} {'Records':>8} {'Date start':<12} {'Date end':<12} {'Key?':>5} {'KeyOK':>5}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        nk = "Y" if r.get("needs_key") else "N"
        kp = "Y" if r.get("key_present") else ("n/a" if not r.get("needs_key") else "N")
        if not r.get("needs_key"):
            kp = "n/a"
        st = _status_symbol(str(r.get("status", "")))
        print(
            f"{str(r.get('source','')):<44} {st:<6} {int(r.get('records',0) or 0):>8} "
            f"{str(r.get('date_start','')):<12} {str(r.get('date_end','')):<12} {nk:>5} {str(kp):>5}"
        )

    if errors:
        print("\n--- module-level failures ---")
        for name, msg in errors:
            print(name)
            print(msg)

    n_files, total_b = _disk_usage_raw()
    print(f"\ndata/raw disk usage: {n_files} files, {total_b / (1024 * 1024):.2f} MiB total (csv+json)")

    bad = [r for r in rows if str(r.get("status", "")).upper() not in ("OK", "PROBE_OK", "SKIP_NO_KEY")]
    if bad:
        print("\n--- rows with non-OK status (see notes) ---")
        for r in bad:
            print(f"- {r.get('source')}: {r.get('status')} | {r.get('notes', '')[:240]}")

    need_fred = any(
        r.get("needs_key") and not r.get("key_present") and "FRED" in str(r.get("source", ""))
        for r in rows
    )
    if need_fred:
        print("\n--- API key (if missing) ---")
        print("FRED: https://fred.stlouisfed.org/docs/api/api_key.html")


if __name__ == "__main__":
    main()
