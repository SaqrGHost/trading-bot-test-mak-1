import pandas as pd

from trading.scalping_strategy import ScalpingStrategy
from trading.breakout_strategy import BreakoutStrategy
from trading.risk_management import get_risk_parameters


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


def test_scalping_strategy_generates_signal():
    df = _build_df([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    strat = ScalpingStrategy()
    signal = strat.generate_signal("BTCUSDT", {"1m": df})
    assert signal["signal"] in {"buy", "sell", "hold"}
    assert 0.0 <= signal["confidence"] <= 1.0


def test_breakout_strategy_detects_breakout():
    prices = [1] * 20 + [3]  # last close breaks above previous highs
    df = _build_df(prices)
    strat = BreakoutStrategy()
    signal = strat.generate_signal("BTCUSDT", {"15m": df})
    assert signal["signal"] == "buy"


def test_risk_management_levels():
    params = get_risk_parameters("Low")
    assert params.leverage == 2
    assert params.stop_loss_pct == 1.0
