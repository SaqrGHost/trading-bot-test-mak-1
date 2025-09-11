"""Initialise the SQLite database used by the bot."""

from __future__ import annotations

import asyncio
from pathlib import Path

from database.db_manager import DatabaseManager


async def main() -> None:
    data_dir = Path(__file__).parent / "data"
    data_dir.mkdir(exist_ok=True)
    db_url = f"sqlite:///{data_dir / 'trading_bot.db'}"
    manager = DatabaseManager(db_url)
    await manager.initialize()


if __name__ == "__main__":
    asyncio.run(main())
