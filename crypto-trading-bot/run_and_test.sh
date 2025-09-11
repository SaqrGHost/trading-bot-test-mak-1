#!/bin/bash
set -e
python init_db.py
python -m bot.telegram_bot
