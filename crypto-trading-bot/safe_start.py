#!/usr/bin/env python3
"""
Safe Start Script
Safely starts the bot with proper error handling and checks
"""

import asyncio
import sys
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

async def safe_start():
    """Safely start the trading bot with comprehensive checks"""
    
    print("🚀 Safe Bot Startup")
    print("=" * 40)
    
    # Step 1: Test imports
    print("1️⃣ Testing imports...")
    try:
        from utils.config import Config
        from utils.logger import setup_logging
        from bot.telegram_bot import TelegramBot
        from database.db_manager import DatabaseManager
        print("   ✅ All imports successful")
    except Exception as e:
        print(f"   ❌ Import failed: {e}")
        return False
    
    # Step 2: Setup logging
    print("2️⃣ Setting up logging...")
    try:
        setup_logging()
        logger = logging.getLogger(__name__)
        print("   ✅ Logging configured")
    except Exception as e:
        print(f"   ❌ Logging setup failed: {e}")
        return False
    
    # Step 3: Load config
    print("3️⃣ Loading configuration...")
    try:
        config = Config()
        if not config.TELEGRAM_TOKEN:
            print("   ❌ TELEGRAM_TOKEN missing")
            return False
        if not config.BINANCE_API_KEY:
            print("   ❌ BINANCE_API_KEY missing")
            return False
        print(f"   ✅ Config loaded ({'Testnet' if config.USE_TESTNET else 'Live'})")
    except Exception as e:
        print(f"   ❌ Config failed: {e}")
        return False
    
    # Step 4: Initialize database
    print("4️⃣ Initializing database...")
    try:
        db_manager = DatabaseManager()
        await db_manager.initialize()
        print("   ✅ Database ready")
    except Exception as e:
        print(f"   ❌ Database failed: {e}")
        return False
    
    # Step 5: Test connections
    print("5️⃣ Testing connections...")
    try:
        from telegram import Bot
        bot = Bot(config.TELEGRAM_TOKEN)
        bot_info = await bot.get_me()
        print(f"   ✅ Telegram: @{bot_info.username}")
        
        from binance.client import Client
        binance_client = Client(
            config.BINANCE_API_KEY,
            config.BINANCE_SECRET_KEY,
            testnet=config.USE_TESTNET
        )
        binance_client.ping()
        print("   ✅ Binance connection OK")
        
    except Exception as e:
        print(f"   ❌ Connection test failed: {e}")
        return False
    
    # Step 6: Start bot
    print("6️⃣ Starting bot...")
    try:
        telegram_bot = TelegramBot(config, db_manager)
        
        if not await telegram_bot.initialize():
            print("   ❌ Bot initialization failed")
            return False
        
        print("   ✅ Bot initialized")
        print("\n🎉 Starting Telegram bot...")
        print("   Press Ctrl+C to stop")
        print("   Check your Telegram for the startup message!")
        
        # Start the bot
        await telegram_bot.start()
        
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
        return True
    except Exception as e:
        print(f"   ❌ Bot startup failed: {e}")
        logger.exception("Full error details:")
        return False

def main():
    """Main function with Windows compatibility"""
    try:
        if sys.platform.startswith('win'):
            # Windows event loop policy
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        success = asyncio.run(safe_start())
        
        if success:
            print("\n✅ Bot shutdown completed successfully")
        else:
            print("\n❌ Bot startup failed")
            print("\nTroubleshooting:")
            print("1. Check your .env file")
            print("2. Verify API keys")
            print("3. Test internet connection")
            print("4. Run: python test_bot_connection.py")
        
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()