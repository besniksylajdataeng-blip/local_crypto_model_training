"""
Production-parity feature engineering — Databricks `BTC Prediction - Production` cell 5.

Do not change formulas without updating the production notebook. Column names and order
match the notebook’s `feature_cols` (insertion order after drops, not alphabetized).
"""
from __future__ import annotations

from typing import List, Tuple

import numpy as np
import pandas as pd
import ta


def engineer_features(df_all: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Build the same feature matrix as production cell 5 (75 columns before dropna).

    Expected: `open`, `high`, `low`, `close`, `volume_btc`, `volume_usdt`, DatetimeIndex.
    """
    df = df_all.copy()

    # ============================================================
    # 1. TECHNICAL INDICATORS
    # ============================================================
    for window in [7, 14, 24, 48, 168]:
        df[f"sma_{window}"] = ta.trend.sma_indicator(df["close"], window=window)
        df[f"ema_{window}"] = ta.trend.ema_indicator(df["close"], window=window)

    df["rsi_14"] = ta.momentum.rsi(df["close"], window=14)
    df["rsi_24"] = ta.momentum.rsi(df["close"], window=24)

    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    df["macd_diff"] = macd.macd_diff()

    bb = ta.volatility.BollingerBands(df["close"], window=20)
    df["bb_upper"] = bb.bollinger_hband()
    df["bb_lower"] = bb.bollinger_lband()
    df["bb_width"] = bb.bollinger_wband()
    df["bb_pct"] = bb.bollinger_pband()

    df["atr_14"] = ta.volatility.average_true_range(df["high"], df["low"], df["close"], window=14)

    stoch = ta.momentum.StochasticOscillator(df["high"], df["low"], df["close"])
    df["stoch_k"] = stoch.stoch()
    df["stoch_d"] = stoch.stoch_signal()

    # ============================================================
    # 2. NORMALIZED PRICE FEATURES
    # ============================================================
    for window in [7, 14, 24, 48, 168]:
        df[f"close_to_sma_{window}"] = df["close"] / df[f"sma_{window}"] - 1
        df[f"close_to_ema_{window}"] = df["close"] / df[f"ema_{window}"] - 1

    for window in [24, 168]:
        roll_mean = df["close"].rolling(window).mean()
        roll_std = df["close"].rolling(window).std()
        df[f"zscore_{window}"] = (df["close"] - roll_mean) / roll_std.replace(0, np.nan)

    df["candle_range"] = df["high"] - df["low"]
    df["body_pct"] = (df["close"] - df["open"]) / df["candle_range"].replace(0, np.nan)
    df["upper_shadow_pct"] = (df["high"] - df[["open", "close"]].max(axis=1)) / df["candle_range"].replace(0, np.nan)
    df["lower_shadow_pct"] = (df[["open", "close"]].min(axis=1) - df["low"]) / df["candle_range"].replace(0, np.nan)
    df["range_pct"] = df["candle_range"] / df["close"]
    df["range_position"] = (df["close"] - df["low"]) / df["candle_range"].replace(0, np.nan)
    df["atr_pct"] = df["atr_14"] / df["close"]

    # ============================================================
    # 3. MULTI-SCALE MOMENTUM
    # ============================================================
    for lag in [1, 2, 3, 4, 6, 8, 12, 24, 48, 72, 168]:
        df[f"return_{lag}h"] = df["close"].pct_change(lag) * 100

    df["return_accel_1h"] = df["return_1h"] - df["return_1h"].shift(1)
    df["return_accel_3h"] = df["return_3h"] - df["return_3h"].shift(3)
    df["return_accel_24h"] = df["return_24h"] - df["return_24h"].shift(24)
    df["momentum_div_1_24"] = df["return_1h"] - df["return_24h"] / 24
    df["momentum_div_6_168"] = df["return_6h"] / 6 - df["return_168h"] / 168

    # ============================================================
    # 4. VOLATILITY REGIME
    # ============================================================
    df["vol_1h"] = df["close"].pct_change().abs()
    df["vol_24h"] = df["close"].pct_change().rolling(24).std() * 100
    df["vol_168h"] = df["close"].pct_change().rolling(168).std() * 100
    df["vol_ratio_24_168"] = df["vol_24h"] / df["vol_168h"].replace(0, np.nan)
    # Production notebook (exact):
    df["vol_percentile_720"] = df["vol_24h"].rolling(720).apply(
        lambda x: (x.iloc[-1] > x[:-1]).mean() if len(x) > 1 else 0.5,
        raw=False,
    )
    # Faster alternative (differs slightly from production): rolling(720).rank(pct=True)
    df["vol_of_vol"] = df["vol_24h"].rolling(72).std()
    df["parkinson_vol"] = np.sqrt(
        (1 / (4 * np.log(2))) * (np.log(df["high"] / df["low"])) ** 2
    ).rolling(24).mean()

    # ============================================================
    # 5. VOLUME-PRICE FEATURES
    # ============================================================
    df["volume_sma_24"] = df["volume_btc"].rolling(24).mean()
    df["volume_ratio"] = df["volume_btc"] / df["volume_sma_24"].replace(0, np.nan)
    vol_mean = df["volume_btc"].rolling(168).mean()
    vol_std = df["volume_btc"].rolling(168).std()
    df["volume_zscore"] = (df["volume_btc"] - vol_mean) / vol_std.replace(0, np.nan)
    df["vol_weighted_return"] = df["return_1h"] * df["volume_ratio"]
    df["vol_weighted_return_24h"] = df["vol_weighted_return"].rolling(24).sum()
    df["price_up"] = (df["return_1h"] > 0).astype(int)
    df["vol_up"] = (df["volume_btc"] > df["volume_btc"].shift(1)).astype(int)
    df["vol_price_diverge"] = (df["price_up"] != df["vol_up"]).astype(int)
    df["vol_price_diverge_6h"] = df["vol_price_diverge"].rolling(6).mean()

    # ============================================================
    # 6. STREAK / SEQUENTIAL
    # ============================================================
    up = (df["close"] > df["close"].shift(1)).astype(int)
    df["up_streak"] = up.groupby((up != up.shift()).cumsum()).cumcount() + 1
    df["up_streak"] = df["up_streak"] * up
    down = (df["close"] < df["close"].shift(1)).astype(int)
    df["down_streak"] = down.groupby((down != down.shift()).cumsum()).cumcount() + 1
    df["down_streak"] = df["down_streak"] * down
    df["net_streak"] = df["up_streak"] - df["down_streak"]
    for window in [6, 12, 24]:
        df[f"win_rate_{window}h"] = up.rolling(window).mean()

    # ============================================================
    # 7. TIME FEATURES
    # ============================================================
    df["hour"] = df.index.hour
    df["day_of_week"] = df.index.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)
    df["dow_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7)
    df["dow_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7)

    # ============================================================
    # DROP RAW PRICE COLUMNS (non-stationary)
    # ============================================================
    raw_price_cols = ["open", "high", "low", "close", "volume_btc", "volume_usdt", "candle_range"]
    for window in [7, 14, 24, 48, 168]:
        raw_price_cols.extend([f"sma_{window}", f"ema_{window}"])

    df = df.drop(columns=[c for c in raw_price_cols if c in df.columns], errors="ignore")

    target_cols_old = ["target_close", "target_open", "target_high", "target_low"]
    feature_cols = [c for c in df.columns if c not in target_cols_old and c != "_current_close"]

    if len(feature_cols) != 75:
        raise ValueError(f"Expected 75 features, got {len(feature_cols)}: {sorted(feature_cols)}")

    out = df[feature_cols]
    return out, feature_cols


def assert_feature_count(feature_cols: List[str], n: int = 75) -> None:
    if len(feature_cols) != n:
        raise ValueError(f"Expected {n} features, got {len(feature_cols)}")
