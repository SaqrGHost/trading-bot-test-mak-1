"""
Main Telegram Bot Class
Core Telegram bot implementation with all trading functionality
"""

import logging
import asyncio
from typing import Optional, Dict, Any
import pytz
from datetime import datetime, timedelta

from telegram import Update, BotCommand
from telegram.ext import (
    Application, ApplicationBuilder, CommandHandler, 
    CallbackQueryHandler, ContextTypes, MessageHandler, filters
)
from telegram.error import TelegramError, NetworkError, TimedOut

from bot.handlers import BotHandlers
from trading.scalping_strategy import ScalpingStrategy
from trading.binance_client import BinanceClientWrapper
from database.db_manager import DatabaseManager
from utils.helpers import format_datetime

class TelegramBot:
    """Main Telegram bot class managing all trading operations"""
    
    def __init__(self, config, db_manager: DatabaseManager):
        self.config = config
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
        
        # Core components
        self.application: Optional[Application] = None
        self.binance_client: Optional[BinanceClientWrapper] = None
        self.strategy: Optional[ScalpingStrategy] = None
        self.handlers: Optional[BotHandlers] = None
        
        # Bot state
        self.is_running = False
        self.start_time: Optional[datetime] = None
        self.error_count = 0
        self.last_error_time: Optional[datetime] = None
        
        # User management
        self.active_users = set()
        self.user_last_activity = {}
        
    async def initialize(self) -> bool:
        """Initialize all bot components"""
        try:
            self.logger.info("🔧 Initializing Telegram bot...")
            
            # Initialize Binance client
            self.binance_client = BinanceClientWrapper(
                api_key=self.config.BINANCE_API_KEY,
                api_secret=self.config.BINANCE_SECRET_KEY,
                testnet=self.config.USE_TESTNET
            )
            
            if not await self.binance_client.initialize():
                self.logger.error("❌ Failed to initialize Binance client")
                return False
            
            # Initialize trading strategy
            self.strategy = ScalpingStrategy(
                config=self.config,
                binance_client=self.binance_client,
                db_manager=self.db_manager
            )
            
            if not await self.strategy.initialize():
                self.logger.error("❌ Failed to initialize trading strategy")
                return False
            
            # Initialize bot handlers
            self.handlers = BotHandlers(
                config=self.config,
                binance_client=self.binance_client,
                db_manager=self.db_manager,
                strategy=self.strategy
            )
            
            # Build Telegram application
            self.application = (
                ApplicationBuilder()
                .token(self.config.TELEGRAM_TOKEN)
                .build()
            )
            
            # Set up handlers
            await self._setup_handlers()
            
            # Set bot commands
            await self._set_bot_commands()
            
            self.logger.info("✅ Telegram bot initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Telegram bot: {e}")
            return False
    
    async def _setup_handlers(self):
        """Set up all message and callback handlers"""
        try:
            # Command handlers
            self.application.add_handler(
                CommandHandler("start", self.handlers.start_command)
            )
            self.application.add_handler(
                CommandHandler("status", self.handlers.status_command)
            )
            self.application.add_handler(
                CommandHandler("help", self.handlers.help_command)
            )
            self.application.add_handler(
                CommandHandler("balance", self.handlers.balance_command)
            )
            self.application.add_handler(
                CommandHandler("positions", self.handlers.positions_command)
            )
            self.application.add_handler(
                CommandHandler("stop", self.handlers.emergency_stop_command)
            )
            
            # Callback query handler
            self.application.add_handler(
                CallbackQueryHandler(self.handlers.callback_query_handler)
            )
            
            # Message handler for unauthorized users
            self.application.add_handler(
                MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_unauthorized_message)
            )
            
            # Error handler
            self.application.add_error_handler(self._error_handler)
            
            self.logger.info("✅ Bot handlers configured")
            
        except Exception as e:
            self.logger.error(f"Error setting up handlers: {e}")
            raise
    
    async def _set_bot_commands(self):
        """Set bot commands for the Telegram menu"""
        try:
            commands = [
                BotCommand("start", "🚀 Initialize the trading bot"),
                BotCommand("status", "📊 Show current status"),
                BotCommand("balance", "💰 Check account balance"),
                BotCommand("positions", "📈 View open positions"),
                BotCommand("stop", "🛑 Emergency stop all trading"),
                BotCommand("help", "ℹ️ Show help information"),
            ]
            
            await self.application.bot.set_my_commands(commands)
            self.logger.info("✅ Bot commands set successfully")
            
        except Exception as e:
            self.logger.warning(f"Failed to set bot commands: {e}")
    
    async def start(self):
        """Start the Telegram bot"""
        if self.is_running:
            self.logger.warning("⚠️ Bot is already running")
            return
        
        try:
            self.logger.info("🚀 Starting Telegram bot...")
            self.start_time = datetime.now(pytz.UTC)
            self.is_running = True
            
            # Send startup notification to authorized users
            await self._send_startup_notification()
            
            # Start the application
            await self.application.initialize()
            await self.application.start()
            
            # Start polling for updates
            await self.application.updater.start_polling(
                drop_pending_updates=True,
                allowed_updates=Update.ALL_TYPES
            )
            
            self.logger.info("✅ Telegram bot started successfully")
            
            # Keep running until stopped
            await self._keep_alive()
            
        except Exception as e:
            self.logger.error(f"❌ Error starting Telegram bot: {e}")
            raise
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the Telegram bot gracefully"""
        if not self.is_running:
            return
        
        try:
            self.logger.info("🛑 Stopping Telegram bot...")
            self.is_running = False
            
            # Send shutdown notification
            await self._send_shutdown_notification()
            
            # Stop strategy if running
            if self.strategy and self.strategy.is_running:
                await self.strategy.stop()
            
            # Stop application
            if self.application:
                await self.application.updater.stop()
                await self.application.stop()
                await self.application.shutdown()
            
            # Close Binance client
            if self.binance_client:
                await self.binance_client.close()
            
            self.logger.info("✅ Telegram bot stopped successfully")
            
        except Exception as e:
            self.logger.error(f"Error stopping bot: {e}")
    
    async def _keep_alive(self):
        """Keep the bot alive and handle periodic tasks"""
        last_health_check = datetime.now(pytz.UTC)
        health_check_interval = 300  # 5 minutes
        
        while self.is_running:
            try:
                current_time = datetime.now(pytz.UTC)
                
                # Periodic health check
                if (current_time - last_health_check).total_seconds() >= health_check_interval:
                    await self._health_check()
                    last_health_check = current_time
                
                # Cleanup inactive user sessions
                await self._cleanup_user_sessions()
                
                # Sleep for 1 second
                await asyncio.sleep(1)
                
            except asyncio.CancelledError:
                self.logger.info("Bot keep-alive cancelled")
                break
            except Exception as e:
                self.logger.error(f"Error in keep-alive loop: {e}")
                await asyncio.sleep(5)
    
    async def _health_check(self):
        """Perform periodic health checks"""
        try:
            # Check Binance connection
            if self.binance_client:
                is_healthy = await self.binance_client.health_check()
                if not is_healthy:
                    self.logger.warning("⚠️ Binance connection unhealthy")
                    # Attempt to reconnect
                    await self.binance_client.initialize()
            
            # Check database connection
            try:
                with self.db_manager.get_session() as session:
                    session.execute("SELECT 1")
                self.logger.debug("✅ Database connection healthy")
            except Exception as e:
                self.logger.warning(f"⚠️ Database connection issue: {e}")
            
            # Log system status
            self.logger.debug(
                f"🔍 Health check - "
                f"Uptime: {self._get_uptime()}, "
                f"Active users: {len(self.active_users)}, "
                f"Errors: {self.error_count}"
            )
            
        except Exception as e:
            self.logger.error(f"Error in health check: {e}")
    
    async def _cleanup_user_sessions(self):
        """Clean up inactive user sessions"""
        try:
            current_time = datetime.now(pytz.UTC)
            inactive_timeout = 3600  # 1 hour
            
            inactive_users = []
            
            for user_id, last_activity in self.user_last_activity.items():
                if (current_time - last_activity).total_seconds() > inactive_timeout:
                    inactive_users.append(user_id)
            
            # Remove inactive users
            for user_id in inactive_users:
                self.active_users.discard(user_id)
                del self.user_last_activity[user_id]
                self.logger.debug(f"Cleaned up inactive session for user {user_id}")
                
        except Exception as e:
            self.logger.error(f"Error cleaning up user sessions: {e}")
    
    async def _send_startup_notification(self):
        """Send startup notification to authorized users"""
        try:
            if not self.config.AUTHORIZED_USERS:
                return
            
            startup_message = (
                "🚀 <b>Trading Bot Started</b>\n\n"
                f"🕒 <b>Start Time:</b> {format_datetime(self.start_time)}\n"
                f"🌍 <b>Environment:</b> {'🧪 Testnet' if self.config.USE_TESTNET else '🔴 Live Trading'}\n"
                f"📊 <b>Symbols:</b> {len(self.config.trading.DEFAULT_SYMBOLS)}\n"
                f"⚖️ <b>Risk per Trade:</b> {self.config.trading.RISK_PER_TRADE * 100:.1f}%\n\n"
                "Bot is ready to receive commands!"
            )
            
            for user_id in self.config.AUTHORIZED_USERS:
                try:
                    await self.application.bot.send_message(
                        chat_id=user_id,
                        text=startup_message,
                        parse_mode='HTML'
                    )
                    self.logger.debug(f"Sent startup notification to user {user_id}")
                except Exception as e:
                    self.logger.warning(f"Failed to send startup notification to {user_id}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error sending startup notifications: {e}")
    
    async def _send_shutdown_notification(self):
        """Send shutdown notification to active users"""
        try:
            if not self.active_users:
                return
            
            uptime = self._get_uptime()
            
            shutdown_message = (
                "🛑 <b>Trading Bot Shutting Down</b>\n\n"
                f"⏱️ <b>Uptime:</b> {uptime}\n"
                f"📢 <b>Total Errors:</b> {self.error_count}\n\n"
                "The bot will stop processing commands.\n"
                "Thank you for using the trading bot!"
            )
            
            for user_id in self.active_users:
                try:
                    await self.application.bot.send_message(
                        chat_id=user_id,
                        text=shutdown_message,
                        parse_mode='HTML'
                    )
                    self.logger.debug(f"Sent shutdown notification to user {user_id}")
                except Exception as e:
                    self.logger.warning(f"Failed to send shutdown notification to {user_id}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error sending shutdown notifications: {e}")
    
    async def _handle_unauthorized_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle messages from unauthorized users"""
        user_id = update.effective_user.id
        
        if not self.config.is_user_authorized(user_id):
            await update.message.reply_text(
                "❌ <b>Access Denied</b>\n\n"
                "You are not authorized to use this bot.\n"
                "Please contact the administrator if you need access.",
                parse_mode='HTML'
            )
            
            self.logger.warning(
                f"Unauthorized access attempt from user {user_id} "
                f"({update.effective_user.username or 'No username'})"
            )
            return
        
        # Update user activity
        self.active_users.add(user_id)
        self.user_last_activity[user_id] = datetime.now(pytz.UTC)
        
        # Handle as regular message
        await update.message.reply_text(
            "ℹ️ Please use the /start command to access the bot menu.",
            parse_mode='HTML'
        )
    
    async def _error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Global error handler for the bot"""
        try:
            self.error_count += 1
            self.last_error_time = datetime.now(pytz.UTC)
            
            # Log the error
            if isinstance(context.error, NetworkError):
                self.logger.warning(f"Network error: {context.error}")
            elif isinstance(context.error, TimedOut):
                self.logger.warning(f"Request timed out: {context.error}")
            elif isinstance(context.error, TelegramError):
                self.logger.error(f"Telegram error: {context.error}")
            else:
                self.logger.error(f"Unexpected error: {context.error}", exc_info=context.error)
            
            # Try to notify user if update is available
            if isinstance(update, Update) and update.effective_chat:
                try:
                    error_message = (
                        "❌ <b>An error occurred</b>\n\n"
                        "The bot encountered an issue processing your request. "
                        "Please try again or contact support if the problem persists.\n\n"
                        f"Error ID: {self.error_count}"
                    )
                    
                    if update.callback_query:
                        await update.callback_query.edit_message_text(
                            error_message,
                            parse_mode='HTML'
                        )
                    elif update.message:
                        await update.message.reply_text(
                            error_message,
                            parse_mode='HTML'
                        )
                except Exception as notify_error:
                    self.logger.error(f"Failed to notify user about error: {notify_error}")
            
            # If too many errors, consider restarting critical components
            if self.error_count > 50 and self.last_error_time:
                time_since_start = (self.last_error_time - self.start_time).total_seconds()
                if time_since_start < 3600:  # Less than 1 hour
                    self.logger.critical(
                        f"Too many errors ({self.error_count}) in short time. "
                        "Consider checking bot health."
                    )
                    
        except Exception as handler_error:
            self.logger.error(f"Error in error handler: {handler_error}")
    
    def _get_uptime(self) -> str:
        """Get bot uptime as formatted string"""
        if not self.start_time:
            return "Unknown"
        
        uptime = datetime.now(pytz.UTC) - self.start_time
        
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"
    
    async def send_notification(self, message: str, user_id: Optional[int] = None, 
                              parse_mode: str = 'HTML'):
        """Send notification to user(s)"""
        try:
            if user_id:
                # Send to specific user
                await self.application.bot.send_message(
                    chat_id=user_id,
                    text=message,
                    parse_mode=parse_mode
                )
            else:
                # Send to all active users
                for active_user in self.active_users:
                    try:
                        await self.application.bot.send_message(
                            chat_id=active_user,
                            text=message,
                            parse_mode=parse_mode
                        )
                    except Exception as e:
                        self.logger.warning(f"Failed to send notification to {active_user}: {e}")
                        
        except Exception as e:
            self.logger.error(f"Error sending notification: {e}")
    
    async def broadcast_trading_alert(self, alert_type: str, message: str, priority: str = "normal"):
        """Broadcast trading alerts to all users"""
        try:
            alert_emojis = {
                "signal": "📊",
                "trade": "💼",
                "profit": "💰",
                "loss": "⚠️",
                "error": "❌",
                "warning": "⚠️",
                "info": "ℹ️"
            }
            
            emoji = alert_emojis.get(alert_type, "📢")
            
            formatted_message = (
                f"{emoji} <b>{alert_type.upper()} ALERT</b>\n\n"
                f"{message}\n\n"
                f"<i>{format_datetime(datetime.now(pytz.UTC))}</i>"
            )
            
            if priority == "high":
                # For high priority alerts, also add urgency indicators
                formatted_message = f"🚨 URGENT 🚨\n\n{formatted_message}"
            
            await self.send_notification(formatted_message)
            
        except Exception as e:
            self.logger.error(f"Error broadcasting trading alert: {e}")
    
    def get_bot_status(self) -> Dict[str, Any]:
        """Get comprehensive bot status"""
        return {
            "is_running": self.is_running,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "uptime": self._get_uptime(),
            "error_count": self.error_count,
            "last_error_time": self.last_error_time.isoformat() if self.last_error_time else None,
            "active_users": len(self.active_users),
            "environment": "testnet" if self.config.USE_TESTNET else "live",
            "strategy_running": self.strategy.is_running if self.strategy else False,
            "binance_connected": self.binance_client.is_connected if self.binance_client else False
        }
    
    async def restart_strategy(self):
        """Restart the trading strategy"""
        try:
            self.logger.info("🔄 Restarting trading strategy...")
            
            if self.strategy and self.strategy.is_running:
                await self.strategy.stop()
                await asyncio.sleep(2)
            
            if self.strategy:
                # Reinitialize strategy
                await self.strategy.initialize()
                
                # Start strategy in background
                asyncio.create_task(self.strategy.start())
                
                await self.broadcast_trading_alert(
                    "info", 
                    "Trading strategy has been restarted successfully."
                )
            
        except Exception as e:
            self.logger.error(f"Error restarting strategy: {e}")
            await self.broadcast_trading_alert(
                "error", 
                f"Failed to restart trading strategy: {str(e)}"
            )
    
    async def emergency_shutdown(self, reason: str = "Emergency shutdown"):
        """Perform emergency shutdown of all trading operations"""
        try:
            self.logger.critical(f"🚨 Emergency shutdown triggered: {reason}")
            
            # Broadcast emergency notification
            await self.broadcast_trading_alert(
                "warning",
                f"🚨 EMERGENCY SHUTDOWN\n\nReason: {reason}\n\n"
                "All trading operations are being stopped immediately.",
                priority="high"
            )
            
            # Stop strategy
            if self.strategy:
                await self.strategy.stop()
            
            # Close all positions if possible
            try:
                open_positions = self.db_manager.get_open_positions()
                for position in open_positions:
                    order_side = 'SELL' if position.side.value == 'BUY' else 'BUY'
                    await self.binance_client.place_market_order(
                        symbol=position.symbol,
                        side=order_side,
                        quantity=position.remaining_quantity
                    )
            except Exception as close_error:
                self.logger.error(f"Error closing positions during emergency: {close_error}")
            
            # Final notification
            await self.broadcast_trading_alert(
                "info",
                "Emergency shutdown completed. Please check your positions manually.",
                priority="high"
            )
            
        except Exception as e:
            self.logger.critical(f"Error during emergency shutdown: {e}")

# Context manager for graceful shutdown
class BotManager:
    """Context manager for graceful bot lifecycle management"""
    
    def __init__(self, config, db_manager):
        self.config = config
        self.db_manager = db_manager
        self.bot: Optional[TelegramBot] = None
        
    async def __aenter__(self):
        self.bot = TelegramBot(self.config, self.db_manager)
        
        if not await self.bot.initialize():
            raise RuntimeError("Failed to initialize bot")
        
        return self.bot
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.bot:
            await self.bot.stop()
        
        if exc_type:
            logging.getLogger(__name__).error(
                f"Bot manager exited with exception: {exc_type.__name__}: {exc_val}"
            )