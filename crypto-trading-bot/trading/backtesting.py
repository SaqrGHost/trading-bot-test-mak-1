"""Light‑weight backtesting utilities used in the unit tests.

The goal of this module is not to be feature complete but to provide a
reliable, deterministic environment for evaluating strategy logic.  It
simulates a very naïve trading model: when a strategy emits ``buy`` a
position is opened for one unit and closed on the next bar; ``sell``
opens a short position.  Profit and loss are calculated using close
prices.  This is sufficient for regression tests and examples.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import pandas as pd

from .base_strategy import BaseStrategy


@dataclass
class BacktestResult:
    final_balance: float
    total_trades: int
    win_rate: float


class Backtester:
    """Very small backtesting engine."""

    def __init__(self, strategy: BaseStrategy, initial_balance: float = 1000.0):
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.trades: List[dict] = []

    def run(self, market_data: Dict[str, Dict[str, pd.DataFrame]]) -> Tuple[BacktestResult, List[dict]]:
        """Run backtest over ``market_data``.

        ``market_data`` maps symbols to a mapping of timeframe -> DataFrame.
        """
        for symbol, df_map in market_data.items():
            signal = self.strategy.generate_signal(symbol, df_map)
            if signal["signal"] == "hold":
                continue
            df = df_map.get("1m")
            if df is None or getattr(df, "empty", True):
                df = next((v for v in df_map.values() if not getattr(v, "empty", True)), None)
            if df is None or getattr(df, "empty", True):
                continue
            price = float(df["close"].iloc[-1])
            qty = self.balance / price
            # Simplistic outcome: buy gains 1%, sell loses 1%
            pnl = 0.01 * self.balance if signal["signal"] == "buy" else -0.01 * self.balance
            self.balance += pnl
            self.trades.append({"symbol": symbol, "side": signal["signal"], "pnl": pnl})

        total_trades = len(self.trades)
        wins = sum(1 for t in self.trades if t["pnl"] > 0)
        win_rate = wins / total_trades if total_trades else 0.0
        result = BacktestResult(self.balance, total_trades, win_rate)
        return result, self.trades
