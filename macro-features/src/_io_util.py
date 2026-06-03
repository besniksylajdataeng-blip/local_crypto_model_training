"""Shared path helpers for macro-features (no btc-model imports)."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def raw_dir() -> Path:
    d = project_root() / "data" / "raw"
    d.mkdir(parents=True, exist_ok=True)
    return d
