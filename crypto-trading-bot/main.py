#!/usr/bin/env python3
"""
Crypto Trading Bot - Main Entry Point
Author: AI Assistant
Description: Production-ready cryptocurrency trading bot with Telegram integration
"""
import asyncio
import sys
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.config import Config
from utils.logger import setup_logging
from bot.telegram_bot import TelegramBot
from database.db_manager import DatabaseManager

async def main():
    """Main application entry point"""
    try:
        # Setup logging
        setup_logging()
        logger = logging.getLogger(__name__)
        
        logger.info("🚀 Starting Crypto Trading Bot...")
        
        # Load configuration
        config = Config()
        
        # Validate required configuration
        if not config.TELEGRAM_TOKEN:
            logger.error("❌ TELEGRAM_TOKEN not found in environment variables")
            return
            
        if not config.BINANCE_API_KEY or not config.BINANCE_SECRET_KEY:
            logger.error("❌ Binance API credentials not found in environment variables")
            return
            
        # Initialize database
        db_manager = DatabaseManager()
        await db_manager.initialize()
        logger.info("✅ Database initialized")
        
        # Create Telegram bot instance
        telegram_bot = TelegramBot(config, db_manager)
        logger.info("✅ Telegram bot instance created")
        
        # Initialize the bot (this sets up self.application)
        if not await telegram_bot.initialize():
            logger.error("❌ Failed to initialize Telegram bot")
            return
        
        logger.info("✅ Telegram bot initialized successfully")
        
        # Start the bot
        await telegram_bot.start()
        
    except KeyboardInterrupt:
        logger.info("🛑 Received shutdown signal")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        logger.exception("Full error details:")
        raise
    finally:
        logger.info("👋 Crypto Trading Bot stopped")

if __name__ == "__main__":
    # Handle Windows event loop policy
    if sys.platform.startswith('win'):
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    # Run the application
    asyncio.run(main())