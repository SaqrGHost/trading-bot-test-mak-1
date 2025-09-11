"""Simplified scalping strategy based on moving average comparison.

The strategy calculates a fast and slow exponential moving average on the
latest available timeframe data (preferably ``1m``).  If the fast EMA is
above the slow EMA a ``buy`` signal is produced, if it is below a
``sell`` signal is produced, otherwise ``hold`` is returned.

This implementation intentionally keeps the logic compact so it can be
unit tested easily while still demonstrating the interface used by the
real bot.  It is robust against missing or empty dataframes.
"""

from __future__ import annotations

from typing import Dict

import pandas as pd

from .base_strategy import BaseStrategy


class ScalpingStrategy(BaseStrategy):
    """EMA based scalping strategy."""

    short_span: int = 5
    long_span: int = 20

    def generate_signal(self, symbol: str, market_data: Dict[str, pd.DataFrame]):
        df = market_data.get("1m")
        if df is None or getattr(df, "empty", True):
            df = next((v for v in market_data.values() if not getattr(v, "empty", True)), None)
            if df is None or getattr(df, "empty", True):
                return {"signal": "hold", "confidence": 0.0, "details": {}}

        prices = df["close"].astype(float).ffill().bfill()
        short_ema = prices.ewm(span=self.short_span, adjust=False).mean()
        long_ema = prices.ewm(span=self.long_span, adjust=False).mean()

        short_val = float(short_ema.iloc[-1])
        long_val = float(long_ema.iloc[-1])

        if short_val > long_val:
            signal = "buy"
        elif short_val < long_val:
            signal = "sell"
        else:
            signal = "hold"

        confidence = min(abs(short_val - long_val) / long_val if long_val else 0.0, 1.0)
        return {
            "signal": signal,
            "confidence": float(confidence),
            "details": {"short_ema": short_val, "long_ema": long_val},
        }
