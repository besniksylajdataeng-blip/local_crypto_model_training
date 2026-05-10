"""Smoke-verify deploy package: configs, model JSON, imports."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ["fil", "snx", "chz", "zec", "eos", "flow", "knc"]


def load_json(p: Path):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    errs = []
    rows = []

    for slug in ASSETS:
        cfg_path = ROOT / "models" / slug / "config.json"
        try:
            cfg = load_json(cfg_path)
        except Exception as e:
            errs.append(f"{slug} config: {e}")
            continue

        req = (
            "asset",
            "pair",
            "kraken_pair",
            "model_variant",
            "model_path",
            "threshold_pct",
            "timeframe",
            "features_version",
            "walk_forward_score",
            "walk_forward_avg_pf",
            "deployed_date",
            "supabase_table_predictions",
            "supabase_table_candles",
        )
        missing = [k for k in req if k not in cfg]
        if missing:
            errs.append(f"{slug} config missing keys: {missing}")

        mrel = cfg.get("model_path", "")
        mpath = ROOT / "models" / slug / mrel.replace("\\", "/").lstrip("/")
        try:
            raw = mpath.read_text(encoding="utf-8")
            json.loads(raw)
        except Exception as e:
            errs.append(f"{slug} model JSON {mpath}: {e}")

        rows.append((slug.upper(), cfg.get("pair"), float(cfg.get("threshold_pct", 0))))

        for script in (
            f"predict_{slug}.py",
            f"backfill_{slug}_candles.py",
            f"enrich_{slug}_actuals.py",
        ):
            sp = ROOT / script
            if not sp.is_file():
                errs.append(f"missing {script}")
                continue
            spec = importlib.util.spec_from_file_location(f"_chk_{slug}_{script}", sp)
            if spec is None or spec.loader is None:
                errs.append(f"cannot load spec {script}")
                continue
            mod = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(mod)
            except Exception as e:
                errs.append(f"import {script}: {e}")

    fp = ROOT / "features.py"
    if not fp.is_file():
        errs.append("missing shared features.py")

    if errs:
        print("FAILURES:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print("All checks passed.\n")
    print("| Asset | Pair | threshold_pct |")
    print("|-------|------|---------------|")
    for a, p, t in rows:
        print(f"| {a} | {p} | {t} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
