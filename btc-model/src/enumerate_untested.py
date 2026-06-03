"""
Enumerate every *USD_60.csv in master_q4/ that hasn't been smoke-tested yet.
Outputs: asset tag, csv path, estimated 4hr bar count (file lines / 4).
Skips: stablecoins, fiat pairs, gold, wrapped tokens, already-tested coins.
"""
import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MASTER_Q4 = REPO / "Kraken_OHLCVT" / "master_q4"

# -------------------------------------------------------------------
# ALREADY TESTED (asset tags as they'd be passed to --asset)
# -------------------------------------------------------------------
ALREADY_TESTED = {
    # Deployed
    "ETH", "SOL", "DOT", "MATIC", "POL",
    # Legacy
    "BTC", "XBT",
    # Ready
    "FIL", "SNX", "CHZ", "ZEC",
    # Candidates
    "SAND", "XTZ",
    # Shelved
    "MKR", "ADA", "LINK", "TIA",
    # Failed smoke (all batches)
    "PENDLE", "XRP", "IMX", "SHIB", "AVAX", "KAVA", "DOGE", "XDG",
    "SUI", "GRT", "CRV", "LTC", "INJ", "STX", "COMP", "MANA",
    "UNI", "ATOM", "NEAR", "ENJ", "RENDER", "MELANIA", "SEI",
    "AAVE", "ARB", "FET", "OP",
}

# CSV filename prefixes that map to already-tested tags
# (for pairs where Kraken ticker != common symbol)
ALREADY_TESTED_CSV_PREFIXES = {
    "XBTUSD",    # BTC
    "XDGUSD",    # DOGE
    "MATICUSD",  # POL
    "POLUSD",    # POL
    "RENDERUSD", # RENDER
    "RNDRUSD",   # RENDER (Kraken's RNDR ticker)
}

# -------------------------------------------------------------------
# SKIP: stablecoins, fiat, wrapped, non-tradeable
# -------------------------------------------------------------------
SKIP_PREFIXES = {
    # USD-pegged stablecoins
    "USDC", "USDT", "USDS", "USDD", "USDE", "USDG", "USDQ", "USDR", "USDU",
    "USDUC", "USD1", "DAI", "PYUSD", "TUSD", "RLUSD", "GUSD", "SUSD", "UST",
    "USTAL", "STBL", "FRAX", "LUSD", "CRVUSD", "MKRUSD",  # wait MKR is already tested
    "TBTC",  # wrapped BTC (tracks BTC price)
    # Euro stablecoins
    "EURC", "EURS", "EURQ", "EURR", "EURT", "EUROP",
    # Fiat
    "EUR", "GBP", "AUD", "CHF", "JPY", "MXN", "TGBP", "GBPUSD",
    # Gold / commodity tokens
    "PAXG", "XAUT",
    # Kraken-specific products / indices
    "KFEE",
    # Clearly wrapped / staked
    "WBTC", "LSETH", "LSSOL", "METH", "CMETH", "MSOL", "JITOSOL",
    "STETH", "WSTETH", "CBETH",
    # Reward tokens / internal
    "KP3R",  # Keep3rV1 - very unusual, keep for now; actually test it
}

# Exact prefixes (full asset part before USD_60.csv) to skip
SKIP_EXACT = {
    # Stablecoins
    "DAI", "USDC", "USDT", "USDS", "USDD", "USDE", "USDG", "USDQ", "USDR",
    "USDUC", "USD1", "PYUSD", "TUSD", "RLUSD", "GUSD", "SUSD", "UST",
    "STBL", "EURC", "EURS", "EURQ", "EURR", "EURT", "EUROP",
    # Fiat / currency
    "EUR", "GBP", "AUD", "CHF", "JPY", "TGBP", "EUROC", "MXNB",
    # Precious metals
    "PAXG", "XAUT",
    # Wrapped / staked (price tracks underlying, no independent signal)
    "WBTC", "LSETH", "LSSOL", "METH", "CMETH", "MSOL", "JITOSOL", "TBTC",
    # Indexes / leveraged products
    "XBTPY",  # XBT perp-yield
    "ETHPY",  # ETH perp-yield
    # Kraken internal
    "KFEE",
    # Already in ALREADY_TESTED but different CSV name
    "XBT",
    "XDG",
    "RNDR",   # same as RENDER
}

def csv_to_tag(csv_name: str) -> str:
    """ZECUSD_60.csv -> ZEC"""
    return csv_name.replace("USD_60.csv", "").upper()

def estimate_4h_bars(csv_path: Path) -> int:
    """Count lines in file (= 1hr bars) and divide by 4 for 4hr bars."""
    try:
        count = 0
        with open(csv_path, "rb") as f:
            for _ in f:
                count += 1
        return count // 4
    except Exception:
        return 0

def main():
    files = sorted(MASTER_Q4.glob("*USD_60.csv"))
    
    candidates = []
    skipped_already = []
    skipped_skip = []
    
    for f in files:
        name = f.name  # e.g. ZECUSD_60.csv
        tag = csv_to_tag(name)
        prefix = name.replace("USD_60.csv", "")
        
        # Check already tested
        if tag in ALREADY_TESTED or prefix in ALREADY_TESTED_CSV_PREFIXES:
            skipped_already.append(tag)
            continue
        
        # Check skip list
        if prefix in SKIP_EXACT:
            skipped_skip.append(f"{tag} (stablecoin/fiat/wrapped)")
            continue
        
        candidates.append((tag, f, name))
    
    print(f"\n{'='*70}")
    print(f"ENUMERATION RESULTS")
    print(f"Total USD_60.csv files: {len(files)}")
    print(f"Already tested: {len(skipped_already)}")
    print(f"Skipped (stablecoin/fiat/etc): {len(skipped_skip)}")
    print(f"Candidates to test: {len(candidates)}")
    print(f"{'='*70}")
    
    print(f"\n{'='*70}")
    print(f"{'Tag':<15} {'4hr bars':>10}  CSV")
    print(f"{'-'*70}")
    
    runnable = []
    too_few = []
    
    for tag, fpath, fname in candidates:
        bars = estimate_4h_bars(fpath)
        rel = f"Kraken_OHLCVT/master_q4/{fname}"
        if bars >= 2000:
            runnable.append((tag, bars, rel))
            status = "RUN"
        else:
            too_few.append((tag, bars))
            status = f"SKIP<2000"
        print(f"{tag:<15} {bars:>10}  {status}  {fname}")
    
    print(f"\n{'='*70}")
    print(f"Runnable (>=2000 4hr bars): {len(runnable)}")
    print(f"Skipped (too few bars):     {len(too_few)}")
    print(f"\nRUNNABLE LIST (in order):")
    for i, (tag, bars, rel) in enumerate(runnable, 1):
        print(f"  {i:3d}. {tag:<15} {bars:>8} bars  {rel}")
    
    if too_few:
        print(f"\nSKIPPED (too few bars):")
        for tag, bars in too_few:
            print(f"  {tag:<15} ~{bars} 4hr bars")

if __name__ == "__main__":
    main()
