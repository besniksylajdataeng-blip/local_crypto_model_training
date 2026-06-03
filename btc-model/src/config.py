"""
Central defaults for the BTC return training pipeline.
"""
from __future__ import annotations

from typing import Literal

# Default candle interval for new training runs (CLI can override).
INTERVAL: Literal["1h", "4h"] = "4h"
INTERVAL_DEFAULT = INTERVAL  # alias used by loaders / CLIs

# Wall-clock hours represented by one row (for docs / weight half-life).
BAR_HOURS_MAP = {"1h": 1, "4h": 4}

# Signal threshold: |pred| must exceed to count as a trade in evaluate.py
SIGNAL_THRESHOLD = {"1h": 0.05, "4h": 0.12}

# Round-trip fee (% points) — unchanged from production evaluator
FEE_ROUND_TRIP_PCT = 0.04


def normalize_interval(s: str) -> str:
    x = (s or "").strip().lower()
    if x in ("1h", "1hr", "60m", "60min"):
        return "1h"
    if x in ("4h", "4hr", "240m"):
        return "4h"
    raise ValueError(f"Unknown interval {s!r}; use 1h or 4h")


def bar_hours_for(interval: str) -> int:
    return BAR_HOURS_MAP[normalize_interval(interval)]


def default_threshold_for(interval: str) -> float:
    return float(SIGNAL_THRESHOLD[normalize_interval(interval)])
