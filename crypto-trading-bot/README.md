# Crypto Trading Bot (Minimal Example)

This repository contains a compact, self‑contained example of a
cryptocurrency trading bot with Telegram integration.  The focus is on
providing a clear structure and unit‑testable components rather than a
fully fledged trading system.

## Features

* Basic Telegram bot entry point (`bot/telegram_bot.py`).
* Two example strategies – **scalping** and **breakout** – implementing a
  shared `BaseStrategy` interface.
* Simple risk‑management helper with five risk levels.
* Lightweight backtesting utilities.
* Minimal Binance client wrapper returning synthetic data so the project
  can run without external network access.
* SQLite database models and initialisation script.
* Unit tests covering strategies, backtesting and Binance wrapper.

## Quick start

```bash
python install.py       # install dependencies
python init_db.py       # create `data/trading_bot.db`
python -m bot.telegram_bot  # start Telegram bot (requires TELEGRAM_TOKEN)
```

## Switching to live trading

The included Binance client is a mock; live trading is **not** supported
in this minimal example.  To connect to the real Binance API replace the
implementation in `trading/binance_client.py` with calls to the official
SDK and ensure you understand the risks involved.

## Backtesting

Use the `trading.backtesting.Backtester` class with any strategy that
implements `BaseStrategy`:

```python
from trading.backtesting import Backtester
from trading.scalping_strategy import ScalpingStrategy

backtester = Backtester(ScalpingStrategy())
result, trades = backtester.run({"BTCUSDT": {"1m": df}})
print(result)
```

Backtest results include final balance, total trade count and win rate.

## Exports

Placeholder directories (`data/`, `logs/`, `charts/`, `exports/`) are
provided for completeness.
