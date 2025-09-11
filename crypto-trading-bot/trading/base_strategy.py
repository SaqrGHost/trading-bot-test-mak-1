from __future__ import annotations

"""Base strategy interface for trading strategies."""

from abc import ABC, abstractmethod
from typing import Dict, Optional

import pandas as pd


class BaseStrategy(ABC):
    """Abstract base class for all trading strategies.

    Strategies operate on a mapping of timeframe strings to
    :class:`pandas.DataFrame` instances containing OHLCV data.  Each
    subclass must implement :meth:`generate_signal` and return a
    dictionary with the following structure::

        {
            "signal": "buy" | "sell" | "hold",
            "confidence": float,  # 0-1
            "details": dict       # strategy specific information
        }

    The default constructor accepts an optional ``config`` dictionary so
    every strategy shares a unified signature.  Sub-classes may pull
    specific values from this configuration but should always function
    with ``config=None`` for ease of testing.
    """

    def __init__(self, config: Optional[dict] = None) -> None:
        self.config = config or {}

    @abstractmethod
    def generate_signal(
        self, symbol: str, market_data: Dict[str, pd.DataFrame]
    ) -> Dict[str, object]:
        """Generate a trading signal for ``symbol``.

        Parameters
        ----------
        symbol:
            Trading symbol (e.g. ``"BTCUSDT"``).
        market_data:
            Mapping of timeframe (``"1m"``, ``"5m"`` ...) to DataFrame.  Each
            DataFrame must contain at least ``open``, ``high``, ``low`` and
            ``close`` columns.  Implementations **must** check for ``None``
            or empty DataFrames before operating on them.
        """
        raise NotImplementedError
