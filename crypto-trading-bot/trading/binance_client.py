"""Minimal Binance client wrapper used for testing.

The real project interacts with Binance's HTTP/WebSocket APIs.  For the
purposes of unit testing in this kata we provide a deterministic,
network‑free subset of that behaviour.  Functions either return mock data
or simulate the expected responses from the live client.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict

import numpy as np
import pandas as pd


@dataclass
class BinanceClient:
    api_key: str
    api_secret: str
    testnet: bool = True


def create_binance_client_from_env(testnet: bool = True) -> BinanceClient:
    """Create a client using environment variables.

    The function does **not** perform any network requests; it merely
    reads ``BINANCE_API_KEY`` and ``BINANCE_API_SECRET`` from the
    environment.  Missing keys are acceptable for testnet use.
    """

    return BinanceClient(
        api_key=os.getenv("BINANCE_API_KEY", ""),
        api_secret=os.getenv("BINANCE_API_SECRET", ""),
        testnet=testnet,
    )


def get_klines(symbol: str, interval: str, limit: int = 200) -> pd.DataFrame:
    """Return a synthetic OHLCV DataFrame.

    The data is randomly generated but deterministic in shape.  It is
    sufficient for exercising strategy logic without contacting Binance.
    """

    timestamps = pd.date_range(end=pd.Timestamp.utcnow(), periods=limit, freq="1min")
    data = {
        "open": np.random.random(size=limit) * 100 + 100,
        "high": np.random.random(size=limit) * 100 + 150,
        "low": np.random.random(size=limit) * 100 + 80,
        "close": np.random.random(size=limit) * 100 + 120,
        "volume": np.random.random(size=limit) * 10,
    }
    df = pd.DataFrame(data, index=timestamps)
    df.index.name = "timestamp"
    return df


def place_market_order(symbol: str, side: str, quantity: float, test: bool = True) -> Dict[str, object]:
    """Simulate placement of a market order.

    In ``test`` mode the function simply returns a dictionary describing
    the order; in live mode the same behaviour is used to avoid any
    external dependencies during testing.
    """

    return {
        "symbol": symbol,
        "side": side.upper(),
        "quantity": float(quantity),
        "status": "FILLED",
        "test": bool(test),
    }
