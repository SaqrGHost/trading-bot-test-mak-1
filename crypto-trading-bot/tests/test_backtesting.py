import pandas as pd

from trading.scalping_strategy import ScalpingStrategy
from trading.backtesting import Backtester


def _build_df(prices):
    return pd.DataFrame(
        {
            "open": prices,
            "high": [p + 1 for p in prices],
            "low": [p - 1 for p in prices],
            "close": prices,
            "volume": [1] * len(prices),
        }
    )


def test_backtester_runs():
    df = _build_df([1, 2, 3, 4, 5, 6, 7])
    strategy = ScalpingStrategy()
    backtester = Backtester(strategy)
    result, trades = backtester.run({"BTCUSDT": {"1m": df}})
    assert result.total_trades >= 0
    assert isinstance(result.final_balance, float)
    assert isinstance(trades, list)
