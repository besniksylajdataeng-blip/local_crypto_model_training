import json, os, sys

RESULTS = "btc-model/results"
COINS = ["EOS", "DASH", "1INCH", "PEPE", "FLOW", "FXS", "KNC"]

for asset in COINS:
    p = os.path.join(RESULTS, f"walk_forward_{asset}_4h.json")
    if not os.path.exists(p):
        print(f"{asset}: NO FILE")
        continue
    with open(p) as f:
        data = json.load(f)
    s = data.get("summary", {})
    if not s:
        print(f"{asset}: no summary key")
        continue
    robust = s.get("profitable_pf_ge_1", "?")
    total  = s.get("windows_evaluated", "?")
    avg_pf = round(s.get("avg_profit_factor", 0), 3)
    label  = s.get("robustness_label", "?")
    ww = s.get("worst_window", {}) or {}
    worst_pf  = round(ww.get("profit_factor", 0), 3)
    worst_pnl = round(ww.get("total_pnl", 0), 2)
    verdict = "READY" if isinstance(robust, int) and robust >= 5 else ("CANDIDATE" if isinstance(robust, int) and robust == 4 else "SHELVED")
    print(f"{asset}: {robust}/{total} ROBUST  avg_PF={avg_pf}  worst_PF={worst_pf}  worst_PnL={worst_pnl:.1f}%  label={label}  -> {verdict}")
