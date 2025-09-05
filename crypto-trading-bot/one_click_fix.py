#!/usr/bin/env python3
"""
One Click Fix - Everything in one script
"""

print("🚀 One Click Fix for Crypto Trading Bot")
print("=" * 50)

# Step 1: Apply SSL fixes immediately
print("1. Applying SSL fixes...")
import ssl
import urllib3
import warnings
import os

urllib3.disable_warnings()
warnings.filterwarnings('ignore')
os.environ['PYTHONHTTPSVERIFY'] = '0'

original_context = ssl.create_default_context
def bypass_context(*args, **kwargs):
    context = original_context(*args, **kwargs)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context
ssl.create_default_context = bypass_context
print("   ✅ SSL bypass applied")

# Step 2: Test imports
print("\n2. Testing imports...")
try:
    from pathlib import Path
    import sys
    project_root = Path(__file__).parent
    sys.path.insert(0, str(project_root))
    
    from utils.config import Config
    print("   ✅ Config")
    
    from telegram import Bot
    print("   ✅ Telegram")
    
    from binance.client import Client
    print("   ✅ Binance")
    
except Exception as e:
    print(f"   ❌ Import error: {e}")
    input("Press Enter to exit...")
    exit(1)

# Step 3: Test connections
print("\n3. Testing connections...")
try:
    config = Config()
    
    # Test Telegram
    import asyncio
    bot = Bot(config.TELEGRAM_TOKEN)
    bot_info = asyncio.run(bot.get_me())
    print(f"   ✅ Telegram: @{bot_info.username}")
    
    # Test Binance
    client = Client(
        config.BINANCE_API_KEY,
        config.BINANCE_SECRET_KEY,
        testnet=True,
        requests_params={'verify': False}
    )
    client.ping()
    account = client.get_account()
    print("   ✅ Binance: Connected")
    
except Exception as e:
    print(f"   ❌ Connection error: {e}")
    input("Press Enter to exit...")
    exit(1)

# Step 4: Success
print("\n" + "=" * 50)
print("🎉 ALL TESTS PASSED!")
print("\nThe bot is ready to run!")
print("Execute: python main.py")
print("\nOr for safe start: python safe_start.py")

input("\nPress Enter to exit...")