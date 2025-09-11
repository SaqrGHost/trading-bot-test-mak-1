"""Trading package exposing strategy and utility classes."""

from .base_strategy import BaseStrategy
from .scalping_strategy import ScalpingStrategy
from .breakout_strategy import BreakoutStrategy
from .risk_management import get_risk_parameters, RiskParameters
from .backtesting import Backtester, BacktestResult
from .binance_client import (
    BinanceClient,
    create_binance_client_from_env,
    get_klines,
    place_market_order,
)

__all__ = [
    "BaseStrategy",
    "ScalpingStrategy",
    "BreakoutStrategy",
    "get_risk_parameters",
    "RiskParameters",
    "Backtester",
    "BacktestResult",
    "BinanceClient",
    "create_binance_client_from_env",
    "get_klines",
    "place_market_order",
]
