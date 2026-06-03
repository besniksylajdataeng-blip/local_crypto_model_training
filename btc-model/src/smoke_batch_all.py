"""
Master smoke test batch runner — 264 untested coins in Kraken_OHLCVT/master_q4/.

Runs 10-trial q50_lowreg 4hr smoke test for every coin with >= 2000 4hr bars
that hasn't already been tested.  After every 10 coins:
  1. Prints a summary table
  2. Appends results to documentation/COIN_SCREENING_RESULTS.md
  3. Appends a status line to documentation/LOCAL_TRAINING_STATUS.md
  4. Appends new COIN entries to the COINS array in documentation/index.html
  5. git commit + push

Invoke from repo root:
    python btc-model/src/smoke_batch_all.py
"""

import json
import os
import subprocess
import sys
import textwrap
import time
from datetime import datetime
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
REPO        = Path(__file__).resolve().parents[2]
RESULTS_DIR = REPO / "btc-model" / "results"
SRC_DIR     = REPO / "btc-model" / "src"
DOC_DIR     = REPO / "documentation"
GH_CLI      = os.environ.get("GH_CLI", "gh")

# ── Runnable coin list (from enumerate_untested.py output) ───────────────────
COINS = [
    ("1INCH",    "Kraken_OHLCVT/master_q4/1INCHUSD_60.csv",    8489),
    ("ACA",      "Kraken_OHLCVT/master_q4/ACAUSD_60.csv",      5486),
    ("ACH",      "Kraken_OHLCVT/master_q4/ACHUSD_60.csv",      6767),
    ("ADX",      "Kraken_OHLCVT/master_q4/ADXUSD_60.csv",      3204),
    ("AEVO",     "Kraken_OHLCVT/master_q4/AEVOUSD_60.csv",     2550),
    ("AGLD",     "Kraken_OHLCVT/master_q4/AGLDUSD_60.csv",     2603),
    ("AIR",      "Kraken_OHLCVT/master_q4/AIRUSD_60.csv",      6146),
    ("AKT",      "Kraken_OHLCVT/master_q4/AKTUSD_60.csv",      7768),
    ("ALCX",     "Kraken_OHLCVT/master_q4/ALCXUSD_60.csv",     4960),
    ("ALGO",     "Kraken_OHLCVT/master_q4/ALGOUSD_60.csv",    12864),
    ("ALICE",    "Kraken_OHLCVT/master_q4/ALICEUSD_60.csv",    3027),
    ("ALPHA",    "Kraken_OHLCVT/master_q4/ALPHAUSD_60.csv",    4369),
    ("ALT",      "Kraken_OHLCVT/master_q4/ALTUSD_60.csv",      2239),
    ("ANKR",     "Kraken_OHLCVT/master_q4/ANKRUSD_60.csv",     8631),
    ("ANT",      "Kraken_OHLCVT/master_q4/ANTUSD_60.csv",      6680),
    ("APE",      "Kraken_OHLCVT/master_q4/APEUSD_60.csv",      8061),
    ("API3",     "Kraken_OHLCVT/master_q4/API3USD_60.csv",     6147),
    ("APT",      "Kraken_OHLCVT/master_q4/APTUSD_60.csv",      6787),
    ("APU",      "Kraken_OHLCVT/master_q4/APUUSD_60.csv",      2451),
    ("ARKM",     "Kraken_OHLCVT/master_q4/ARKMUSD_60.csv",     3128),
    ("ARPA",     "Kraken_OHLCVT/master_q4/ARPAUSD_60.csv",     4119),
    ("AR",       "Kraken_OHLCVT/master_q4/ARUSD_60.csv",       3019),
    ("ASTR",     "Kraken_OHLCVT/master_q4/ASTRUSD_60.csv",     7578),
    ("ATH",      "Kraken_OHLCVT/master_q4/ATHUSD_60.csv",      2464),
    ("ATLAS",    "Kraken_OHLCVT/master_q4/ATLASUSD_60.csv",    6743),
    ("AUDIO",    "Kraken_OHLCVT/master_q4/AUDIOUSD_60.csv",    5120),
    ("AXS",      "Kraken_OHLCVT/master_q4/AXSUSD_60.csv",      9219),
    ("BABY",     "Kraken_OHLCVT/master_q4/BABYUSD_60.csv",     3153),
    ("BADGER",   "Kraken_OHLCVT/master_q4/BADGERUSD_60.csv",   5789),
    ("BAL",      "Kraken_OHLCVT/master_q4/BALUSD_60.csv",      7957),
    ("BAND",     "Kraken_OHLCVT/master_q4/BANDUSD_60.csv",     6452),
    ("BAT",      "Kraken_OHLCVT/master_q4/BATUSD_60.csv",     12561),
    ("BCH",      "Kraken_OHLCVT/master_q4/BCHUSD_60.csv",     18395),
    ("BEAM",     "Kraken_OHLCVT/master_q4/BEAMUSD_60.csv",     3755),
    ("BICO",     "Kraken_OHLCVT/master_q4/BICOUSD_60.csv",     5047),
    ("BIGTIME",  "Kraken_OHLCVT/master_q4/BIGTIMEUSD_60.csv",  2174),
    ("BIT",      "Kraken_OHLCVT/master_q4/BITUSD_60.csv",      4212),
    ("BLUR",     "Kraken_OHLCVT/master_q4/BLURUSD_60.csv",     5501),
    ("BLZ",      "Kraken_OHLCVT/master_q4/BLZUSD_60.csv",      5822),
    ("BNB",      "Kraken_OHLCVT/master_q4/BNBUSD_60.csv",      3176),
    ("BNC",      "Kraken_OHLCVT/master_q4/BNCUSD_60.csv",      5911),
    ("BNT",      "Kraken_OHLCVT/master_q4/BNTUSD_60.csv",      4763),
    ("BOBA",     "Kraken_OHLCVT/master_q4/BOBAUSD_60.csv",     4436),
    ("BODEN",    "Kraken_OHLCVT/master_q4/BODENUSD_60.csv",    2774),
    ("BOND",     "Kraken_OHLCVT/master_q4/BONDUSD_60.csv",     5397),
    ("BONK",     "Kraken_OHLCVT/master_q4/BONKUSD_60.csv",     4417),
    ("BRICK",    "Kraken_OHLCVT/master_q4/BRICKUSD_60.csv",    4022),
    ("BSX",      "Kraken_OHLCVT/master_q4/BSXUSD_60.csv",      6433),
    ("BTT",      "Kraken_OHLCVT/master_q4/BTTUSD_60.csv",      7233),
    ("C98",      "Kraken_OHLCVT/master_q4/C98USD_60.csv",      2308),
    ("CELO",     "Kraken_OHLCVT/master_q4/CELOUSD_60.csv",     3172),
    ("CELR",     "Kraken_OHLCVT/master_q4/CELRUSD_60.csv",     4251),
    ("CFG",      "Kraken_OHLCVT/master_q4/CFGUSD_60.csv",      6792),
    ("CHR",      "Kraken_OHLCVT/master_q4/CHRUSD_60.csv",      4490),
    ("CLOUD",    "Kraken_OHLCVT/master_q4/CLOUDUSD_60.csv",    2783),
    ("COTI",     "Kraken_OHLCVT/master_q4/COTIUSD_60.csv",     6281),
    ("CPOOL",    "Kraken_OHLCVT/master_q4/CPOOLUSD_60.csv",    2999),
    ("CQT",      "Kraken_OHLCVT/master_q4/CQTUSD_60.csv",      7495),
    ("CSM",      "Kraken_OHLCVT/master_q4/CSMUSD_60.csv",      2423),
    ("CTSI",     "Kraken_OHLCVT/master_q4/CTSIUSD_60.csv",     6687),
    ("CVC",      "Kraken_OHLCVT/master_q4/CVCUSD_60.csv",      3746),
    ("CVX",      "Kraken_OHLCVT/master_q4/CVXUSD_60.csv",      6037),
    ("CXT",      "Kraken_OHLCVT/master_q4/CXTUSD_60.csv",      2680),
    ("DASH",     "Kraken_OHLCVT/master_q4/DASHUSD_60.csv",    18020),
    ("DENT",     "Kraken_OHLCVT/master_q4/DENTUSD_60.csv",     5692),
    ("DRIFT",    "Kraken_OHLCVT/master_q4/DRIFTUSD_60.csv",    2845),
    ("DYDX",     "Kraken_OHLCVT/master_q4/DYDXUSD_60.csv",     8657),
    ("DYM",      "Kraken_OHLCVT/master_q4/DYMUSD_60.csv",      3956),
    ("EDGE",     "Kraken_OHLCVT/master_q4/EDGEUSD_60.csv",     3239),
    ("EGLD",     "Kraken_OHLCVT/master_q4/EGLDUSD_60.csv",     7283),
    ("EIGEN",    "Kraken_OHLCVT/master_q4/EIGENUSD_60.csv",    2733),
    ("ENA",      "Kraken_OHLCVT/master_q4/ENAUSD_60.csv",      3360),
    ("ENS",      "Kraken_OHLCVT/master_q4/ENSUSD_60.csv",      6607),
    ("EOS",      "Kraken_OHLCVT/master_q4/EOSUSD_60.csv",     16119),
    ("ETC",      "Kraken_OHLCVT/master_q4/ETCUSD_60.csv",     19641),
    ("ETHFI",    "Kraken_OHLCVT/master_q4/ETHFIUSD_60.csv",    2888),
    ("ETHW",     "Kraken_OHLCVT/master_q4/ETHWUSD_60.csv",     6151),
    ("EUL",      "Kraken_OHLCVT/master_q4/EULUSD_60.csv",      4487),
    ("EWT",      "Kraken_OHLCVT/master_q4/EWTUSD_60.csv",     10173),
    ("FARM",     "Kraken_OHLCVT/master_q4/FARMUSD_60.csv",     3838),
    ("FARTCOIN", "Kraken_OHLCVT/master_q4/FARTCOINUSD_60.csv", 2051),
    ("FHE",      "Kraken_OHLCVT/master_q4/FHEUSD_60.csv",      2872),
    ("FIDA",     "Kraken_OHLCVT/master_q4/FIDAUSD_60.csv",     6088),
    ("FIS",      "Kraken_OHLCVT/master_q4/FISUSD_60.csv",      3778),
    ("FLOKI",    "Kraken_OHLCVT/master_q4/FLOKIUSD_60.csv",    3100),
    ("FLOW",     "Kraken_OHLCVT/master_q4/FLOWUSD_60.csv",    10681),
    ("FLR",      "Kraken_OHLCVT/master_q4/FLRUSD_60.csv",      6502),
    ("FORTH",    "Kraken_OHLCVT/master_q4/FORTHUSD_60.csv",    4134),
    ("FTM",      "Kraken_OHLCVT/master_q4/FTMUSD_60.csv",      6162),
    ("FWOG",     "Kraken_OHLCVT/master_q4/FWOGUSD_60.csv",     2295),
    ("FXS",      "Kraken_OHLCVT/master_q4/FXSUSD_60.csv",      6412),
    ("GALA",     "Kraken_OHLCVT/master_q4/GALAUSD_60.csv",     8396),
    ("GAL",      "Kraken_OHLCVT/master_q4/GALUSD_60.csv",      3946),
    ("GARI",     "Kraken_OHLCVT/master_q4/GARIUSD_60.csv",     5563),
    ("GFI",      "Kraken_OHLCVT/master_q4/GFIUSD_60.csv",      2583),
    ("GHST",     "Kraken_OHLCVT/master_q4/GHSTUSD_60.csv",     5483),
    ("GIGA",     "Kraken_OHLCVT/master_q4/GIGAUSD_60.csv",     2559),
    ("GLMR",     "Kraken_OHLCVT/master_q4/GLMRUSD_60.csv",     7635),
    ("GMT",      "Kraken_OHLCVT/master_q4/GMTUSD_60.csv",      6216),
    ("GMX",      "Kraken_OHLCVT/master_q4/GMXUSD_60.csv",      4780),
    ("GNO",      "Kraken_OHLCVT/master_q4/GNOUSD_60.csv",     13397),
    ("GOAT",     "Kraken_OHLCVT/master_q4/GOATUSD_60.csv",     2142),
    ("GRIFFAIN", "Kraken_OHLCVT/master_q4/GRIFFAINUSD_60.csv", 2006),
    ("GST",      "Kraken_OHLCVT/master_q4/GSTUSD_60.csv",      5432),
    ("GTC",      "Kraken_OHLCVT/master_q4/GTCUSD_60.csv",      3937),
    ("GUN",      "Kraken_OHLCVT/master_q4/GUNUSD_60.csv",      3308),
    ("HDX",      "Kraken_OHLCVT/master_q4/HDXUSD_60.csv",      4199),
    ("HFT",      "Kraken_OHLCVT/master_q4/HFTUSD_60.csv",      4802),
    ("HNT",      "Kraken_OHLCVT/master_q4/HNTUSD_60.csv",      3858),
    ("HONEY",    "Kraken_OHLCVT/master_q4/HONEYUSD_60.csv",    3055),
    ("ICP",      "Kraken_OHLCVT/master_q4/ICPUSD_60.csv",      8245),
    ("ICX",      "Kraken_OHLCVT/master_q4/ICXUSD_60.csv",     11249),
    ("IDEX",     "Kraken_OHLCVT/master_q4/IDEXUSD_60.csv",     4195),
    ("INTR",     "Kraken_OHLCVT/master_q4/INTRUSD_60.csv",     3313),
    ("JASMY",    "Kraken_OHLCVT/master_q4/JASMYUSD_60.csv",    7245),
    ("JTO",      "Kraken_OHLCVT/master_q4/JTOUSD_60.csv",      4101),
    ("JUNO",     "Kraken_OHLCVT/master_q4/JUNOUSD_60.csv",     5939),
    ("JUP",      "Kraken_OHLCVT/master_q4/JUPUSD_60.csv",      4193),
    ("KAR",      "Kraken_OHLCVT/master_q4/KARUSD_60.csv",      6454),
    ("KAS",      "Kraken_OHLCVT/master_q4/KASUSD_60.csv",      2442),
    ("KEEP",     "Kraken_OHLCVT/master_q4/KEEPUSD_60.csv",     7692),
    ("KERNEL",   "Kraken_OHLCVT/master_q4/KERNELUSD_60.csv",   2196),
    ("KEY",      "Kraken_OHLCVT/master_q4/KEYUSD_60.csv",      6144),
    ("KILT",     "Kraken_OHLCVT/master_q4/KILTUSD_60.csv",     6024),
    ("KINT",     "Kraken_OHLCVT/master_q4/KINTUSD_60.csv",     5035),
    ("KIN",      "Kraken_OHLCVT/master_q4/KINUSD_60.csv",      6660),
    ("KMNO",     "Kraken_OHLCVT/master_q4/KMNOUSD_60.csv",     2136),
    ("KNC",      "Kraken_OHLCVT/master_q4/KNCUSD_60.csv",      9200),
    ("KP3R",     "Kraken_OHLCVT/master_q4/KP3RUSD_60.csv",     5501),
    ("KSM",      "Kraken_OHLCVT/master_q4/KSMUSD_60.csv",     11426),
    ("L3",       "Kraken_OHLCVT/master_q4/L3USD_60.csv",       2327),
    ("LCX",      "Kraken_OHLCVT/master_q4/LCXUSD_60.csv",      7124),
    ("LDO",      "Kraken_OHLCVT/master_q4/LDOUSD_60.csv",      7847),
    ("LMWR",     "Kraken_OHLCVT/master_q4/LMWRUSD_60.csv",     4645),
    ("LPT",      "Kraken_OHLCVT/master_q4/LPTUSD_60.csv",      8017),
    ("LRC",      "Kraken_OHLCVT/master_q4/LRCUSD_60.csv",      8493),
    ("LSK",      "Kraken_OHLCVT/master_q4/LSKUSD_60.csv",      9752),
    ("LUNA2",    "Kraken_OHLCVT/master_q4/LUNA2USD_60.csv",    6951),
    ("LUNA",     "Kraken_OHLCVT/master_q4/LUNAUSD_60.csv",     8847),
    ("MASK",     "Kraken_OHLCVT/master_q4/MASKUSD_60.csv",     5879),
    ("MC",       "Kraken_OHLCVT/master_q4/MCUSD_60.csv",       3619),
    ("MEME",     "Kraken_OHLCVT/master_q4/MEMEUSD_60.csv",     2520),
    ("MEW",      "Kraken_OHLCVT/master_q4/MEWUSD_60.csv",      2441),
    ("MINA",     "Kraken_OHLCVT/master_q4/MINAUSD_60.csv",     9919),
    ("MIR",      "Kraken_OHLCVT/master_q4/MIRUSD_60.csv",      7297),
    ("MLN",      "Kraken_OHLCVT/master_q4/MLNUSD_60.csv",     10534),
    ("MNGO",     "Kraken_OHLCVT/master_q4/MNGOUSD_60.csv",     4866),
    ("MNT",      "Kraken_OHLCVT/master_q4/MNTUSD_60.csv",      2732),
    ("MOG",      "Kraken_OHLCVT/master_q4/MOGUSD_60.csv",      2864),
    ("MOODENG",  "Kraken_OHLCVT/master_q4/MOODENGUSD_60.csv",  2096),
    ("MOON",     "Kraken_OHLCVT/master_q4/MOONUSD_60.csv",     4417),
    ("MORPHO",   "Kraken_OHLCVT/master_q4/MORPHOUSD_60.csv",   2418),
    ("MOVR",     "Kraken_OHLCVT/master_q4/MOVRUSD_60.csv",     8331),
    ("MULTI",    "Kraken_OHLCVT/master_q4/MULTIUSD_60.csv",    5359),
    ("MV",       "Kraken_OHLCVT/master_q4/MVUSD_60.csv",       5260),
    ("MXC",      "Kraken_OHLCVT/master_q4/MXCUSD_60.csv",      6006),
    ("NANO",     "Kraken_OHLCVT/master_q4/NANOUSD_60.csv",    12462),
    ("NEIRO",    "Kraken_OHLCVT/master_q4/NEIROUSD_60.csv",    2125),
    ("NMR",      "Kraken_OHLCVT/master_q4/NMRUSD_60.csv",      4196),
    ("NODL",     "Kraken_OHLCVT/master_q4/NODLUSD_60.csv",     4693),
    ("NOS",      "Kraken_OHLCVT/master_q4/NOSUSD_60.csv",      3244),
    ("NYM",      "Kraken_OHLCVT/master_q4/NYMUSD_60.csv",      5067),
    ("OCEAN",    "Kraken_OHLCVT/master_q4/OCEANUSD_60.csv",   10167),
    ("OGN",      "Kraken_OHLCVT/master_q4/OGNUSD_60.csv",      6905),
    ("OMG",      "Kraken_OHLCVT/master_q4/OMGUSD_60.csv",     11450),
    ("ONDO",     "Kraken_OHLCVT/master_q4/ONDOUSD_60.csv",     3772),
    ("ORCA",     "Kraken_OHLCVT/master_q4/ORCAUSD_60.csv",     4916),
    ("OSMO",     "Kraken_OHLCVT/master_q4/OSMOUSD_60.csv",     2711),
    ("OXT",      "Kraken_OHLCVT/master_q4/OXTUSD_60.csv",     10498),
    ("OXY",      "Kraken_OHLCVT/master_q4/OXYUSD_60.csv",      5028),
    ("PENGU",    "Kraken_OHLCVT/master_q4/PENGUUSD_60.csv",    2022),
    ("PEPE",     "Kraken_OHLCVT/master_q4/PEPEUSD_60.csv",     5734),
    ("PERP",     "Kraken_OHLCVT/master_q4/PERPUSD_60.csv",     6011),
    ("PHA",      "Kraken_OHLCVT/master_q4/PHAUSD_60.csv",      7985),
    ("PNUT",     "Kraken_OHLCVT/master_q4/PNUTUSD_60.csv",     2181),
    ("POLIS",    "Kraken_OHLCVT/master_q4/POLISUSD_60.csv",    6208),
    ("POLS",     "Kraken_OHLCVT/master_q4/POLSUSD_60.csv",     3678),
    ("POND",     "Kraken_OHLCVT/master_q4/PONDUSD_60.csv",     4409),
    ("PONKE",    "Kraken_OHLCVT/master_q4/PONKEUSD_60.csv",    2385),
    ("POPCAT",   "Kraken_OHLCVT/master_q4/POPCATUSD_60.csv",   2800),
    ("POWR",     "Kraken_OHLCVT/master_q4/POWRUSD_60.csv",     4322),
    ("PRCL",     "Kraken_OHLCVT/master_q4/PRCLUSD_60.csv",     2244),
    ("PRIME",    "Kraken_OHLCVT/master_q4/PRIMEUSD_60.csv",    2941),
    ("PROMPT",   "Kraken_OHLCVT/master_q4/PROMPTUSD_60.csv",   3083),
    ("PSTAKE",   "Kraken_OHLCVT/master_q4/PSTAKEUSD_60.csv",   3004),
    ("PUFFER",   "Kraken_OHLCVT/master_q4/PUFFERUSD_60.csv",   2455),
    ("PYTH",     "Kraken_OHLCVT/master_q4/PYTHUSD_60.csv",     4468),
    ("QNT",      "Kraken_OHLCVT/master_q4/QNTUSD_60.csv",      8113),
    ("QTUM",     "Kraken_OHLCVT/master_q4/QTUMUSD_60.csv",    13183),
    ("RAD",      "Kraken_OHLCVT/master_q4/RADUSD_60.csv",      4476),
    ("RARE",     "Kraken_OHLCVT/master_q4/RAREUSD_60.csv",     5566),
    ("RARI",     "Kraken_OHLCVT/master_q4/RARIUSD_60.csv",     7951),
    ("RAY",      "Kraken_OHLCVT/master_q4/RAYUSD_60.csv",      6801),
    ("RBC",      "Kraken_OHLCVT/master_q4/RBCUSD_60.csv",      5620),
    ("REN",      "Kraken_OHLCVT/master_q4/RENUSD_60.csv",      8266),
    ("REP",      "Kraken_OHLCVT/master_q4/REPUSD_60.csv",     12174),
    ("REPV2",    "Kraken_OHLCVT/master_q4/REPV2USD_60.csv",    8811),
    ("REQ",      "Kraken_OHLCVT/master_q4/REQUSD_60.csv",      2395),
    ("REZ",      "Kraken_OHLCVT/master_q4/REZUSD_60.csv",      2500),
    ("RLC",      "Kraken_OHLCVT/master_q4/RLCUSD_60.csv",      4922),
    ("ROOK",     "Kraken_OHLCVT/master_q4/ROOKUSD_60.csv",     2110),
    ("RPL",      "Kraken_OHLCVT/master_q4/RPLUSD_60.csv",      5469),
    ("RSR",      "Kraken_OHLCVT/master_q4/RSRUSD_60.csv",      2262),
    ("RUNE",     "Kraken_OHLCVT/master_q4/RUNEUSD_60.csv",     7683),
    ("SAFE",     "Kraken_OHLCVT/master_q4/SAFEUSD_60.csv",     2125),
    ("SAGA",     "Kraken_OHLCVT/master_q4/SAGAUSD_60.csv",     2986),
    ("SAMO",     "Kraken_OHLCVT/master_q4/SAMOUSD_60.csv",     5924),
    ("SBR",      "Kraken_OHLCVT/master_q4/SBRUSD_60.csv",      7178),
    ("SCRT",     "Kraken_OHLCVT/master_q4/SCRTUSD_60.csv",     8120),
    ("SC",       "Kraken_OHLCVT/master_q4/SCUSD_60.csv",      12705),
    ("SDN",      "Kraken_OHLCVT/master_q4/SDNUSD_60.csv",      5035),
    ("SGB",      "Kraken_OHLCVT/master_q4/SGBUSD_60.csv",      8053),
    ("SKY",      "Kraken_OHLCVT/master_q4/SKYUSD_60.csv",      2373),
    ("SPELL",    "Kraken_OHLCVT/master_q4/SPELLUSD_60.csv",    6209),
    ("SPX",      "Kraken_OHLCVT/master_q4/SPXUSD_60.csv",      2309),
    ("SRM",      "Kraken_OHLCVT/master_q4/SRMUSD_60.csv",      8147),
    ("STEP",     "Kraken_OHLCVT/master_q4/STEPUSD_60.csv",     3807),
    ("STG",      "Kraken_OHLCVT/master_q4/STGUSD_60.csv",      4242),
    ("STORJ",    "Kraken_OHLCVT/master_q4/STORJUSD_60.csv",   10237),
    ("STRD",     "Kraken_OHLCVT/master_q4/STRDUSD_60.csv",     2277),
    ("STRK",     "Kraken_OHLCVT/master_q4/STRKUSD_60.csv",     3918),
    ("SUN",      "Kraken_OHLCVT/master_q4/SUNUSD_60.csv",      2042),
    ("SUPER",    "Kraken_OHLCVT/master_q4/SUPERUSD_60.csv",    6153),
    ("SUSHI",    "Kraken_OHLCVT/master_q4/SUSHIUSD_60.csv",    8951),
    ("SWELL",    "Kraken_OHLCVT/master_q4/SWELLUSD_60.csv",    2267),
    ("SYN",      "Kraken_OHLCVT/master_q4/SYNUSD_60.csv",      6030),
    ("SYRUP",    "Kraken_OHLCVT/master_q4/SYRUPUSD_60.csv",    2382),
    ("TAO",      "Kraken_OHLCVT/master_q4/TAOUSD_60.csv",      3289),
    ("TEER",     "Kraken_OHLCVT/master_q4/TEERUSD_60.csv",     3687),
    ("TITCOIN",  "Kraken_OHLCVT/master_q4/TITCOINUSD_60.csv",  3307),
    ("TLM",      "Kraken_OHLCVT/master_q4/TLMUSD_60.csv",      4771),
    ("TNSR",     "Kraken_OHLCVT/master_q4/TNSRUSD_60.csv",     2648),
    ("TOKE",     "Kraken_OHLCVT/master_q4/TOKEUSD_60.csv",     4069),
    ("TON",      "Kraken_OHLCVT/master_q4/TONUSD_60.csv",      2672),
    ("TRAC",     "Kraken_OHLCVT/master_q4/TRACUSD_60.csv",     3009),
    ("TREMP",    "Kraken_OHLCVT/master_q4/TREMPUSD_60.csv",    2756),
    ("TRUMP",    "Kraken_OHLCVT/master_q4/TRUMPUSD_60.csv",    2080),
    ("TRU",      "Kraken_OHLCVT/master_q4/TRUUSD_60.csv",      5253),
    ("TRX",      "Kraken_OHLCVT/master_q4/TRXUSD_60.csv",     12582),
    ("TURBO",    "Kraken_OHLCVT/master_q4/TURBOUSD_60.csv",    3019),
    ("T",        "Kraken_OHLCVT/master_q4/TUSD_60.csv",        4185),
    ("TVK",      "Kraken_OHLCVT/master_q4/TVKUSD_60.csv",      4509),
    ("UMA",      "Kraken_OHLCVT/master_q4/UMAUSD_60.csv",      4646),
    ("UNFI",     "Kraken_OHLCVT/master_q4/UNFIUSD_60.csv",     4717),
    ("WAVES",    "Kraken_OHLCVT/master_q4/WAVESUSD_60.csv",    8588),
    ("WAXL",     "Kraken_OHLCVT/master_q4/WAXLUSD_60.csv",     5400),
    ("WCT",      "Kraken_OHLCVT/master_q4/WCTUSD_60.csv",      2585),
    ("WEN",      "Kraken_OHLCVT/master_q4/WENUSD_60.csv",      2175),
    ("WIF",      "Kraken_OHLCVT/master_q4/WIFUSD_60.csv",      4185),
    ("WIN",      "Kraken_OHLCVT/master_q4/WINUSD_60.csv",      2045),
    ("WOO",      "Kraken_OHLCVT/master_q4/WOOUSD_60.csv",      5532),
    ("W",        "Kraken_OHLCVT/master_q4/WUSD_60.csv",        3666),
    ("XCN",      "Kraken_OHLCVT/master_q4/XCNUSD_60.csv",      6497),
    ("XLM",      "Kraken_OHLCVT/master_q4/XLMUSD_60.csv",     18050),
    ("XMR",      "Kraken_OHLCVT/master_q4/XMRUSD_60.csv",     19329),
    ("XRPRL",    "Kraken_OHLCVT/master_q4/XRPRLUSD_60.csv",    2165),
    ("XRT",      "Kraken_OHLCVT/master_q4/XRTUSD_60.csv",      3905),
    ("YFI",      "Kraken_OHLCVT/master_q4/YFIUSD_60.csv",      9313),
    ("YGG",      "Kraken_OHLCVT/master_q4/YGGUSD_60.csv",      4558),
    ("ZETA",     "Kraken_OHLCVT/master_q4/ZETAUSD_60.csv",     2377),
    ("ZEUS",     "Kraken_OHLCVT/master_q4/ZEUSUSD_60.csv",     3364),
    ("ZK",       "Kraken_OHLCVT/master_q4/ZKUSD_60.csv",       2847),
    ("ZRO",      "Kraken_OHLCVT/master_q4/ZROUSD_60.csv",      3152),
    ("ZRX",      "Kraken_OHLCVT/master_q4/ZRXUSD_60.csv",      8472),
]

# ── Sector / description hints for common tokens ────────────────────────────
SECTOR = {
    "1INCH": "DeFi DEX aggregator", "ACA": "Polkadot DeFi", "ACH": "Payments",
    "ADX": "Ad network", "AEVO": "Options DEX", "AGLD": "Gaming",
    "AIR": "Infrastructure", "AKT": "Decentralized cloud", "ALCX": "DeFi lending",
    "ALGO": "L1 (Algorand)", "ALICE": "Gaming NFT", "ALPHA": "DeFi yield",
    "ALT": "L2 (AltLayer)", "ANKR": "Web3 infra", "ANT": "Governance/DAO",
    "APE": "NFT/Gaming", "API3": "Oracle", "APT": "L1 (Aptos)",
    "APU": "Memecoin", "ARKM": "Intelligence platform", "ARPA": "Privacy/compute",
    "AR": "Permaweb storage", "ASTR": "L1 (Astar)", "ATH": "DeFi",
    "ATLAS": "Gaming (Star Atlas)", "AUDIO": "Music streaming",
    "AXS": "Gaming (Axie)", "BABY": "Meme/L1", "BADGER": "BTC DeFi",
    "BAL": "DeFi DEX (Balancer)", "BAND": "Oracle", "BAT": "Browser ad token",
    "BCH": "Bitcoin fork", "BEAM": "Gaming/privacy", "BICO": "Web3 middleware",
    "BIGTIME": "Gaming NFT", "BIT": "Exchange token", "BLUR": "NFT marketplace",
    "BLZ": "Decentralized storage", "BNB": "Exchange token (BSC)",
    "BNC": "Liquid staking", "BNT": "DeFi DEX (Bancor)", "BOBA": "L2",
    "BODEN": "Memecoin (political)", "BOND": "DeFi bonds", "BONK": "Solana memecoin",
    "BRICK": "Social token", "BSX": "L2 DEX", "BTT": "BitTorrent token",
    "C98": "DeFi wallet", "CELO": "L1 mobile", "CELR": "Interoperability",
    "CFG": "RWA DeFi", "CHR": "Browser NFT", "CLOUD": "Decentralized cloud",
    "COTI": "Payments", "CPOOL": "DeFi lending", "CQT": "Blockchain data",
    "CSM": "Parachain", "CTSI": "Compute oracle", "CVC": "Identity",
    "CVX": "DeFi (Convex/Curve)", "CXT": "Infrastructure",
    "DASH": "Privacy payments", "DENT": "Mobile data", "DRIFT": "Solana DEX",
    "DYDX": "Perp DEX", "DYM": "Modular L1", "EDGE": "CDN/compute",
    "EGLD": "L1 (MultiversX)", "EIGEN": "EigenLayer restaking", "ENA": "Synthetic USD",
    "ENS": "Name service", "EOS": "L1", "ETC": "Ethereum fork",
    "ETHFI": "Liquid restaking", "ETHW": "ETH fork (POW)", "EUL": "DeFi lending",
    "EWT": "Energy Web", "FARM": "DeFi yield", "FARTCOIN": "Solana memecoin",
    "FHE": "Privacy compute", "FIDA": "Solana naming", "FIS": "Liquid staking",
    "FLOKI": "Memecoin", "FLOW": "L1 (Dapper/NFT)", "FLR": "L1 (Flare)",
    "FORTH": "Rebase token", "FTM": "L1 (Fantom)", "FWOG": "Solana memecoin",
    "FXS": "DeFi stablecoin (Frax)", "GALA": "Gaming", "GAL": "Credential NFT",
    "GARI": "Social token", "GFI": "RWA lending", "GHST": "NFT gaming (Aavegotchi)",
    "GIGA": "Solana memecoin", "GLMR": "Polkadot EVM parachain",
    "GMT": "Move-to-earn", "GMX": "Perp DEX", "GNO": "Prediction market / Gnosis",
    "GOAT": "AI memecoin", "GRIFFAIN": "AI agent", "GST": "Move-to-earn",
    "GTC": "Gitcoin grants", "GUN": "Gaming", "HDX": "Hydration DeFi",
    "HFT": "Hashflow DEX", "HNT": "DePIN (Helium)", "HONEY": "DeFi",
    "ICP": "L1 (Internet Computer)", "ICX": "L1 (ICON)", "IDEX": "DEX",
    "INTR": "Interlay BTC DeFi", "JASMY": "IoT/data", "JTO": "Jito staking",
    "JUNO": "Cosmos smart contract", "JUP": "Solana DEX aggregator",
    "KAR": "Karura DeFi", "KAS": "DAG L1 (Kaspa)", "KEEP": "Privacy (tBTC)",
    "KERNEL": "Restaking", "KEY": "Identity", "KILT": "Polkadot identity",
    "KINT": "Kintsugi BTC", "KIN": "Social crypto", "KMNO": "Kamino DeFi",
    "KNC": "DEX aggregator (Kyber)", "KP3R": "Job market DeFi",
    "KSM": "Polkadot canary chain", "L3": "L3 gaming infra", "LCX": "Exchange/RWA",
    "LDO": "Lido liquid staking", "LMWR": "Limewire media",
    "LPT": "Video transcoding", "LRC": "L2 DEX (Loopring)",
    "LSK": "L2 app chain", "LUNA2": "Terra 2.0 (post-crash)", "LUNA": "Terra Classic",
    "MASK": "Social layer Web3", "MC": "GameFi", "MEME": "Memecoin",
    "MEW": "Solana memecoin (cat)", "MINA": "L1 (zero-knowledge)",
    "MIR": "Synthetic stocks", "MLN": "Enzyme finance", "MNGO": "Solana DeFi",
    "MNT": "Mantle L2", "MOG": "Ethereum memecoin", "MOODENG": "Solana memecoin",
    "MOON": "Reddit community", "MORPHO": "DeFi lending optimizer",
    "MOVR": "Moonriver parachain", "MULTI": "Multichain bridge",
    "MV": "GameFi metaverse", "MXC": "IoT DePIN", "NANO": "Feeless payments",
    "NEIRO": "Solana memecoin", "NMR": "Numerai data science",
    "NODL": "Nodle IoT DePIN", "NOS": "DeFi", "NYM": "Privacy mixnet",
    "OCEAN": "AI data marketplace", "OGN": "E-commerce DeFi",
    "OMG": "L2 legacy (OMG Network)", "ONDO": "RWA tokenization",
    "ORCA": "Solana DEX", "OSMO": "Cosmos DEX", "OXT": "Orchid VPN",
    "OXY": "Solana lending", "PENGU": "Pudgy Penguins NFT",
    "PEPE": "Ethereum memecoin", "PERP": "Perp DEX", "PHA": "Privacy compute (Phala)",
    "PNUT": "Squirrel memecoin", "POLIS": "Gaming DAO", "POLS": "Launchpad",
    "POND": "Marlin protocol", "PONKE": "Solana memecoin", "POPCAT": "Solana memecoin",
    "POWR": "Energy Web tokenized", "PRCL": "Parcl RWA", "PRIME": "Parallel gaming",
    "PROMPT": "AI prompt NFT", "PSTAKE": "Liquid staking", "PUFFER": "Restaking",
    "PYTH": "Oracle (Solana)", "QNT": "Enterprise blockchain", "QTUM": "Smart contract L1",
    "RAD": "Radicle code collab", "RARE": "NFT marketplace", "RARI": "NFT/DeFi",
    "RAY": "Raydium Solana DEX", "RBC": "Rubic cross-chain", "REN": "BTC bridge",
    "REP": "Augur prediction", "REPV2": "Augur v2", "REQ": "Payments/invoicing",
    "REZ": "Renzo restaking", "RLC": "iExec cloud compute", "ROOK": "DEX MEV",
    "RPL": "Rocket Pool staking", "RSR": "Reserve Rights", "RUNE": "THORchain DEX",
    "SAFE": "Multisig wallet", "SAGA": "L1 chainlets", "SAMO": "Solana dog memecoin",
    "SBR": "Solana stablecoin AMM", "SCRT": "Privacy (Secret Network)",
    "SC": "Decentralized storage (Sia)", "SDN": "Shiden parachain",
    "SGB": "Songbird (Flare canary)", "SKY": "MakerDAO/Sky rebrand",
    "SPELL": "Abracadabra DeFi", "SPX": "SPX6900 memecoin", "SRM": "Serum DEX",
    "STEP": "Solana analytics", "STG": "Stargate bridge", "STORJ": "Decentralized storage",
    "STRD": "Stride liquid staking", "STRK": "Starknet L2",
    "SUN": "Tron DeFi", "SUPER": "SuperFarm gaming/NFT", "SUSHI": "DEX (Sushiswap)",
    "SWELL": "Liquid restaking", "SYN": "Synapse bridge",
    "SYRUP": "Maple DeFi lending", "TAO": "Bittensor AI",
    "TEER": "Integritee privacy", "TITCOIN": "Adult content token",
    "TLM": "Alien Worlds gaming", "TNSR": "Tensor NFT marketplace",
    "TOKE": "Tokemak DeFi", "TON": "TON blockchain", "TRAC": "OriginTrail data",
    "TREMP": "Political memecoin", "TRUMP": "Political memecoin",
    "TRU": "TrueFi lending", "TRX": "TRON L1", "TURBO": "Ethereum memecoin",
    "T": "Threshold Network (tBTC)", "TVK": "Terra Virtua gaming",
    "UMA": "Optimistic oracle", "UNFI": "DeFi aggregator",
    "WAVES": "L1 (Waves)", "WAXL": "WAX gaming blockchain",
    "WCT": "WalletConnect", "WEN": "Solana JLP memecoin", "WIF": "Solana dog memecoin",
    "WIN": "WinkLink oracle", "WOO": "Exchange/CEX-DeFi", "W": "Wormhole bridge",
    "XCN": "Chain (enterprise)", "XLM": "L1 (Stellar)", "XMR": "Privacy (Monero)",
    "XRPRL": "XRP Ledger AMM", "XRT": "Robonomics IoT", "YFI": "DeFi yield vault",
    "YGG": "Gaming guild DAO", "ZETA": "ZetaChain omnichain", "ZEUS": "Zeus Network",
    "ZK": "ZKsync L2", "ZRO": "LayerZero bridge", "ZRX": "0x DEX protocol",
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def has_signal(pf: float, da: float, pnl: float) -> bool:
    return pf > 1.0 and (da > 52.0 or pnl > 20.0)


def run_smoke(asset: str, csv_path: str, est_bars: int) -> dict:
    """Run 10-trial smoke test. Return dict with results or error info."""
    cmd = [
        sys.executable, str(SRC_DIR / "train_asset.py"),
        "--asset", asset,
        "--csv", csv_path,
        "--trials", "10",
        "--experiments", "q50_lowreg",
    ]
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd, cwd=str(REPO),
            capture_output=True, text=True, timeout=600
        )
        elapsed = time.time() - t0
        if proc.returncode != 0:
            return {"asset": asset, "error": proc.stderr[-500:], "elapsed": elapsed}

        # Parse JSON result — file is xgb_experiments_{ASSET}_4h.json
        json_path = RESULTS_DIR / f"xgb_experiments_{asset}_4h.json"
        if not json_path.exists():
            return {"asset": asset, "error": f"JSON not found: {json_path.name}", "elapsed": elapsed}

        with open(json_path) as f:
            data = json.load(f)

        # data is a list of experiment dicts; grab first (we only run q50_lowreg)
        ev = data[0] if isinstance(data, list) and data else (data if isinstance(data, dict) else {})

        # Extract actual 4hr bar count from stdout if available, else use estimate
        bars = est_bars
        for line in proc.stdout.splitlines():
            if "4h bars after resample" in line:
                try:
                    bars = int(line.split("resample:")[1].split("|")[0].strip())
                except Exception:
                    pass

        threshold = float(ev.get("threshold", 0.0) or 0.0) / 100  # stored as %, convert to fraction
        pf   = float(ev.get("profit_factor",      0.0) or 0.0)
        da   = float(ev.get("dir_acc_trades",      0.0) or 0.0) * 100  # stored as 0-1, convert to %
        pnl  = float(ev.get("total_pnl",           0.0) or 0.0)        # already in %
        n_tr = int(  ev.get("n_trades",             0  ) or 0  )

        return {
            "asset": asset, "bars": bars, "threshold": threshold,
            "pf": pf, "da": da, "pnl": pnl, "n_trades": n_tr,
            "signal": has_signal(pf, da, pnl), "elapsed": elapsed,
        }
    except subprocess.TimeoutExpired:
        return {"asset": asset, "error": "TIMEOUT (>600s)", "elapsed": 600.0}
    except Exception as ex:
        return {"asset": asset, "error": str(ex), "elapsed": time.time() - t0}


def print_batch_table(batch_num: int, results: list):
    print(f"\n{'='*90}")
    print(f"BATCH {batch_num} RESULTS")
    print(f"{'='*90}")
    hdr = f"{'Coin':<10} {'Bars':>7} {'Thr%':>6} {'PF':>6} {'DA%':>6} {'PnL%':>7} {'Trades':>7}  Signal?"
    print(hdr)
    print("-" * 90)
    for r in results:
        if "error" in r:
            print(f"{r['asset']:<10} {'ERROR':>7}  {r['error'][:55]}")
        else:
            sig = "SIGNAL — WF CANDIDATE" if r["signal"] else "no"
            thr_pct = r.get("threshold", 0) * 100
            print(
                f"{r['asset']:<10} {r['bars']:>7} {thr_pct:>5.2f}% {r['pf']:>6.3f} "
                f"{r['da']:>5.1f}% {r['pnl']:>+7.1f}% {r['n_trades']:>7}  {sig}"
            )
    print(f"{'='*90}\n")


def coin_md_row(r: dict, batch_num: int) -> str:
    """Format a COIN_SCREENING_RESULTS.md table row."""
    if "error" in r:
        return (f"| **{r['asset']}** | — | — | ERROR | — | — | — | "
                f"{SECTOR.get(r['asset'], 'Unknown')} | Batch {batch_num} | {r['error'][:80]} |")
    sig = "YES — WF CANDIDATE" if r["signal"] else "no"
    thr_pct = r.get("threshold", 0) * 100
    return (
        f"| **{r['asset']}** | {r['bars']:,} | {thr_pct:.3f}% | {r['pf']:.3f} | "
        f"{r['da']:.1f}% | {r['pnl']:+.1f}% | {r['n_trades']} | "
        f"{SECTOR.get(r['asset'], 'Unknown')} | Batch {batch_num} | "
        f"{'Signal present — needs WF' if r['signal'] else 'No signal'} |"
    )


def verdict_for_html(r: dict) -> str:
    if "error" in r:
        return "FAILED"
    if r["signal"]:
        return "CANDIDATE"
    return "FAILED"


def coin_js_entry(r: dict) -> str:
    """Format a JS object for the COINS array in index.html (matches existing format)."""
    asset   = r["asset"]
    sector  = SECTOR.get(asset, "Unknown")
    if "error" in r:
        err_short = r["error"][:60].replace('"', "'")
        lines = [
            f'  {{ symbol:"{asset}", sector:"{sector}", status:"FAILED",',
            f'    bars:0, threshold:0, smokePF:null, smokeDA:null, smokeTrades:null, smokePnL:null,',
            f'    wfText:null, wfRobust:null, wfAvgPF:null, wfAvgPnL:null, wfWorstPF:null, wfWorstPnL:null,',
            f'    why:"Smoke test error: {err_short}" }}',
        ]
        return "\n".join(lines)
    thr_pct  = r.get("threshold", 0) * 100
    status   = verdict_for_html(r)
    pf_str   = f"{r['pf']:.3f}"   if r["pf"]   else "null"
    da_str   = f"{r['da']:.1f}"   if r["da"]   else "null"
    pnl_str  = f"{r['pnl']:.2f}"  if r["pnl"]  else "null"
    tr_str   = str(r["n_trades"]) if r["n_trades"] else "null"
    note     = "Signal — WF candidate" if r["signal"] else "No signal"
    lines = [
        f'  {{ symbol:"{asset}", sector:"{sector}", status:"{status}",',
        f'    bars:{r["bars"]}, threshold:{thr_pct:.3f}, smokePF:{pf_str}, smokeDA:{da_str}, smokeTrades:{tr_str}, smokePnL:{pnl_str},',
        f'    wfText:null, wfRobust:null, wfAvgPF:null, wfAvgPnL:null, wfWorstPF:null, wfWorstPnL:null,',
        f'    why:"{note}" }}',
    ]
    return "\n".join(lines)


def update_coin_screening(batch_num: int, results: list):
    """Append batch results to COIN_SCREENING_RESULTS.md."""
    md_path = DOC_DIR / "COIN_SCREENING_RESULTS.md"
    today = datetime.now().strftime("%Y-%m-%d")
    signals = [r for r in results if not r.get("error") and r.get("signal")]
    rows = "\n".join(coin_md_row(r, batch_num) for r in results)
    section = f"""

---

## Batch {batch_num} Smoke Test Results — {today}

> Auto-generated batch. 10-trial q50_lowreg 4hr smoke tests. Signal = PF>1.0 AND (DA>52% OR PnL>+20%).

| Coin | Bars | Threshold | Smoke PF | DA% | PnL% | Trades | Sector | Batch | Note |
|------|------|-----------|----------|-----|------|--------|--------|-------|------|
{rows}

**Signals this batch ({len(signals)}):** {', '.join(r['asset'] for r in signals) if signals else 'None'}
"""
    with open(md_path, "a", encoding="utf-8") as f:
        f.write(section)
    print(f"[DOC] Appended batch {batch_num} to COIN_SCREENING_RESULTS.md")


def update_status_md(batch_num: int, results: list, total_tested_so_far: int):
    """Append a one-liner update to LOCAL_TRAINING_STATUS.md."""
    md_path = DOC_DIR / "LOCAL_TRAINING_STATUS.md"
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    signals = [r for r in results if not r.get("error") and r.get("signal")]
    errors  = [r for r in results if r.get("error")]
    line = (
        f"\n- **{today}** — Smoke batch {batch_num} complete: "
        f"{len(results)-len(errors)} tested, {len(errors)} errors, "
        f"{len(signals)} signals ({', '.join(r['asset'] for r in signals) if signals else 'none'}). "
        f"Running total tested: {total_tested_so_far} new coins this session."
    )
    # Insert after the "## Recent Updates" or "## Changelog" heading, or just append
    content = md_path.read_text(encoding="utf-8")
    # Append at the end of file
    with open(md_path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(f"[DOC] Updated LOCAL_TRAINING_STATUS.md batch {batch_num}")


def update_index_html(results: list):
    """Insert new coin JS entries just before // END_COINS_ARRAY marker."""
    html_path = DOC_DIR / "index.html"
    content = html_path.read_text(encoding="utf-8")
    marker = "// END_COINS_ARRAY"
    if marker not in content:
        print("[WARN] Could not find // END_COINS_ARRAY marker in index.html — skipping HTML update")
        return
    entries = ",\n".join(coin_js_entry(r) for r in results) + ","
    content = content.replace(marker, entries + "\n" + marker)
    html_path.write_text(content, encoding="utf-8")
    print(f"[DOC] Updated index.html with {len(results)} new COIN entries")


def git_commit_push(batch_num: int, coins: list):
    """Commit all documentation changes and push."""
    coin_list = ", ".join(coins[:10])
    msg = f"Smoke batch {batch_num}: {coin_list}"
    cmds = [
        ["git", "add", "."],
        ["git", "commit", "-m", msg],
        ["git", "push"],
    ]
    for cmd in cmds:
        result = subprocess.run(cmd, cwd=str(DOC_DIR), capture_output=True, text=True)
        if result.returncode != 0:
            print(f"[GIT WARN] {' '.join(cmd)} failed: {result.stderr[:200]}")
        else:
            print(f"[GIT] {' '.join(cmd[:2])} OK")


# ── Main loop ────────────────────────────────────────────────────────────────

def main():
    total = len(COINS)
    all_results = []
    signals_all = []
    errors_all  = []

    print(f"\n{'='*90}")
    print(f"MASTER SMOKE BATCH — {total} coins to test")
    print(f"Start: {datetime.now()}")
    print(f"{'='*90}\n")

    batch_num   = 1
    batch_results = []

    for idx, (asset, csv_path, est_bars) in enumerate(COINS, 1):
        print(f"[{idx:3d}/{total}] Testing {asset} (~{est_bars:,} 4hr bars)...", flush=True)
        r = run_smoke(asset, csv_path, est_bars)
        all_results.append(r)
        batch_results.append(r)

        if r.get("error"):
            errors_all.append(r)
            print(f"  ERROR: {r['error'][:80]}")
        else:
            flag = " *** SIGNAL — WF CANDIDATE ***" if r["signal"] else ""
            thr_pct = r.get("threshold", 0) * 100
            print(f"  PF={r['pf']:.3f}  DA={r['da']:.1f}%  PnL={r['pnl']:+.1f}%  "
                  f"trades={r['n_trades']}  thr={thr_pct:.3f}%{flag}")
            if r["signal"]:
                signals_all.append(r)

        # Every 10 coins (or final) → report + doc update + commit
        if idx % 10 == 0 or idx == total:
            print_batch_table(batch_num, batch_results)
            update_coin_screening(batch_num, batch_results)
            update_status_md(batch_num, batch_results, idx)
            update_index_html(batch_results)
            git_commit_push(batch_num, [r["asset"] for r in batch_results])
            batch_num    += 1
            batch_results = []

    # ── Final master summary ─────────────────────────────────────────────────
    print(f"\n{'='*90}")
    print(f"FINAL MASTER SUMMARY")
    print(f"{'='*90}")
    print(f"Total coins tested this session:  {len(all_results)}")
    print(f"Successful tests:                 {len(all_results) - len(errors_all)}")
    print(f"Errors:                           {len(errors_all)}")
    print(f"Coins with SIGNAL (WF candidates):{len(signals_all)}")
    print()
    if signals_all:
        print("WF CANDIDATES:")
        for r in signals_all:
            thr_pct = r.get("threshold", 0) * 100
            print(f"  {r['asset']:<12} PF={r['pf']:.3f}  DA={r['da']:.1f}%  "
                  f"PnL={r['pnl']:+.1f}%  trades={r['n_trades']}  "
                  f"thr={thr_pct:.3f}%  [{SECTOR.get(r['asset'], '?')}]")
    print()
    if errors_all:
        print("ERRORS:")
        for r in errors_all:
            print(f"  {r['asset']:<12} {r['error'][:70]}")
    print(f"\nEnd: {datetime.now()}")
    print(f"{'='*90}")

    # Final doc update — write a summary section at the bottom of COIN_SCREENING_RESULTS.md
    today = datetime.now().strftime("%Y-%m-%d")
    summary_section = f"""

---

## Session Summary — {today}

**Bulk smoke-test of all untested coins with ≥ 2000 4hr bars in Kraken_OHLCVT/master_q4/**

| Metric | Value |
|--------|-------|
| Coins tested | {len(all_results)} |
| Successful | {len(all_results) - len(errors_all)} |
| Errors | {len(errors_all)} |
| WF Candidates (signal) | {len(signals_all)} |

### WF Candidates from this session

| Coin | PF | DA% | PnL% | Trades | Sector |
|------|----|-----|------|--------|--------|
{"".join(f'| **{r["asset"]}** | {r["pf"]:.3f} | {r["da"]:.1f}% | {r["pnl"]:+.1f}% | {r["n_trades"]} | {SECTOR.get(r["asset"], "?")} |' + chr(10) for r in signals_all) if signals_all else "| — | — | — | — | — | — |"}

*All coins with fewer than 2000 estimated 4hr bars were pre-filtered (~{281} coins skipped).*
"""
    with open(DOC_DIR / "COIN_SCREENING_RESULTS.md", "a", encoding="utf-8") as f:
        f.write(summary_section)

    # Final commit
    msg = f"Final: smoke batch session complete — {len(signals_all)} WF candidates found"
    subprocess.run(["git", "add", "."], cwd=str(DOC_DIR))
    subprocess.run(["git", "commit", "-m", msg], cwd=str(DOC_DIR))
    subprocess.run(["git", "push"], cwd=str(DOC_DIR))
    print("\n[GIT] Final commit + push done.")


if __name__ == "__main__":
    main()
