"""
CLI alias for compute_high_conviction_threshold.py (90th pct |prediction| on test).

  cd btc-model && python src/high_conviction_threshold.py --asset FIL --variant q50_lowreg

Default CSV: Kraken_OHLCVT/master_q4/{ASSET}USD_60.csv (relative to repo root).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

_PROJECT = Path(__file__).resolve().parents[1]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--asset", required=True)
    p.add_argument("--variant", default="q50_lowreg")
    p.add_argument("--csv", default="")
    p.add_argument("--interval", default="4h")
    p.add_argument("--pct", type=float, default=90.0)
    args = p.parse_args()

    tag = args.asset.strip().upper()
    csv_arg = args.csv.strip()
    if not csv_arg:
        csv_arg = f"Kraken_OHLCVT/master_q4/{tag}USD_60.csv"

    script = _PROJECT / "src" / "compute_high_conviction_threshold.py"
    cmd = [
        sys.executable,
        str(script),
        "--asset",
        tag,
        "--csv",
        csv_arg,
        "--variant",
        args.variant,
        "--interval",
        args.interval,
        "--pct",
        str(args.pct),
    ]
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
