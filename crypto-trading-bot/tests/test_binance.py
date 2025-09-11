from trading.binance_client import (
    create_binance_client_from_env,
    get_klines,
    place_market_order,
)


def test_client_creation():
    client = create_binance_client_from_env()
    assert client.testnet is True


def test_get_klines():
    df = get_klines("BTCUSDT", "1m", limit=10)
    assert len(df) == 10
    assert set(["open", "high", "low", "close", "volume"]).issubset(df.columns)


def test_place_market_order():
    result = place_market_order("BTCUSDT", "buy", 0.1)
    assert result["status"] == "FILLED"
    assert result["test"] is True
