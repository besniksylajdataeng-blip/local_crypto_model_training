"""Load Supabase credentials from repo-root `.env` / `.env.txt`."""
from __future__ import annotations

import os
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parent
_REPO = _PKG.parent


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for name in (".env", ".env.txt"):
        p = _REPO / name
        if p.is_file():
            load_dotenv(p)
            return
    load_dotenv()


def supabase_client():
    from supabase import create_client

    load_env()
    url = (os.getenv("SUPABASE_URL") or "").strip()
    key = (os.getenv("SUPABASE_KEY") or "").strip()
    if not url or not key:
        print(
            "Missing SUPABASE_URL or SUPABASE_KEY in environment (.env at repo root).",
            file=sys.stderr,
        )
        sys.exit(1)
    return create_client(url, key)


def load_asset_config(asset_slug: str) -> dict:
    slug = asset_slug.strip().lower()
    path = _PKG / "models" / slug / "config.json"
    if not path.is_file():
        raise FileNotFoundError(f"Missing config: {path}")
    import json

    with open(path, encoding="utf-8") as f:
        return json.load(f)
