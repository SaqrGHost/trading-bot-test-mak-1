"""Simple breakout trading strategy.

The breakout strategy looks for the latest candle to close above the
previous ``n`` periods' high (bullish breakout) or below the previous
``n`` periods' low (bearish breakout).  The default lookback is 20
periods.  Confidence is proportional to how far the close is beyond the
breakout level.
"""

from __future__ import annotations

from typing import Dict

import pandas as pd

from .base_strategy import BaseStrategy


class BreakoutStrategy(BaseStrategy):
    """Breakout detection strategy."""

    lookback: int = 20

    def generate_signal(self, symbol: str, market_data: Dict[str, pd.DataFrame]):
        df = market_data.get("15m")
        if df is None or getattr(df, "empty", True):
            df = next((v for v in market_data.values() if not getattr(v, "empty", True)), None)
            if df is None or getattr(df, "empty", True):
                return {"signal": "hold", "confidence": 0.0, "details": {}}

        high_roll = df["high"].astype(float).rolling(self.lookback).max()
        low_roll = df["low"].astype(float).rolling(self.lookback).min()
        last_close = float(df["close"].iloc[-1])
        prev_high = float(high_roll.iloc[-2]) if len(high_roll) > 1 else last_close
        prev_low = float(low_roll.iloc[-2]) if len(low_roll) > 1 else last_close

        signal = "hold"
        confidence = 0.0

        if last_close > prev_high:
            signal = "buy"
            distance = (last_close - prev_high) / prev_high if prev_high else 0.0
            confidence = min(abs(distance) * 10.0, 1.0)
        elif last_close < prev_low:
            signal = "sell"
            distance = (prev_low - last_close) / prev_low if prev_low else 0.0
            confidence = min(abs(distance) * 10.0, 1.0)

        return {
            "signal": signal,
            "confidence": float(confidence),
            "details": {
                "last_close": last_close,
                "previous_high": prev_high,
                "previous_low": prev_low,
            },
        }
