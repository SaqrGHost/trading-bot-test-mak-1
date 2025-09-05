"""
Telegram Bot Handlers
Command and callback query handlers for the trading bot
"""

import logging
import asyncio
from typing import Dict, Any, Optional, List
import json
from datetime import datetime, timedelta
import pandas as pd
import pytz

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from bot.keyboards import BotKeyboards
from trading.scalping_strategy import ScalpingStrategy
from trading.backtesting import BacktestEngine, BacktestConfig
from trading.risk_management import RiskManager
from utils.helpers import (
    format_number, format_percentage, format_currency, 
    format_datetime, get_emoji_for_pnl, get_trend_emoji
)
from database.models import SignalType

class BotHandlers:
    """Telegram bot command and callback handlers"""
    
    def __init__(self, config, binance_client, db_manager, strategy: ScalpingStrategy):
        self.config = config
        self.binance_client = binance_client
        self.db_manager = db_manager
        self.strategy = strategy
        self.risk_manager = RiskManager(config, db_manager)
        self.backtest_engine = BacktestEngine(config, db_manager)
        self.keyboards = BotKeyboards()
        self.logger = logging.getLogger(__name__)
        
        # Handler state
        self.user_sessions = {}
        self.active_backtests = {}
        
    # Command Handlers
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        try:
            user_id = update.effective_user.id
            
            # Check authorization
            if not self.config.is_user_authorized(user_id):
                await update.message.reply_text(
                    "❌ Unauthorized access. Contact the bot administrator.",
                    parse_mode=ParseMode.HTML
                )
                return
            
            # Initialize user session
            self.user_sessions[user_id] = {
                'last_activity': datetime.now(pytz.UTC),
                'settings': {},
                'temp_data': {}
            }
            
            welcome_text = (
                "🚀 <b>Crypto Trading Bot</b>\n\n"
                "Welcome to your advanced cryptocurrency scalping bot!\n\n"
                f"🌍 Environment: <b>{'Testnet' if self.config.USE_TESTNET else 'Live Trading'}</b>\n"
                f"📊 Active Symbols: <b>{len(self.config.trading.DEFAULT_SYMBOLS)}</b>\n"
                f"⚖️ Risk per Trade: <b>{self.config.trading.RISK_PER_TRADE * 100:.1f}%</b>\n\n"
                "Use the menu below to control your trading bot:"
            )
            
            await update.message.reply_text(
                welcome_text,
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.main_menu()
            )
            
            self.logger.info(f"User {user_id} started the bot")
            
        except Exception as e:
            self.logger.error(f"Error in start command: {e}")
            await update.message.reply_text("❌ An error occurred. Please try again.")
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        try:
            status_text = await self._generate_status_message()
            
            await update.message.reply_text(
                status_text,
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.quick_actions()
            )
            
        except Exception as e:
            self.logger.error(f"Error in status command: {e}")
            await update.message.reply_text("❌ Error retrieving status.")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = (
            "🤖 <b>Crypto Trading Bot Commands</b>\n\n"
            "/start - Initialize the bot\n"
            "/status - Show current status\n"
            "/balance - Check account balance\n"
            "/positions - View open positions\n"
            "/signals - Recent signals analysis\n"
            "/stop - Emergency stop all trading\n"
            "/help - Show this help message\n\n"
            "💡 <b>Tips:</b>\n"
            "• Use the inline keyboard for easy navigation\n"
            "• Monitor your risk settings regularly\n"
            "• Always test strategies on testnet first\n"
            "• Keep your API keys secure"
        )
        
        await update.message.reply_text(
            help_text,
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.help_menu()
        )
    
    async def balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /balance command"""
        try:
            balance = await self.binance_client.get_balance("USDT")
            account_info = await self.binance_client.get_account_info()
            
            if balance is None or account_info is None:
                await update.message.reply_text("❌ Unable to fetch balance information.")
                return
            
            # Get portfolio risk assessment
            portfolio_risk = await self.risk_manager.assess_portfolio_risk()
            
            balance_text = (
                f"💰 <b>Account Balance</b>\n\n"
                f"Available: <b>{format_currency(balance)}</b>\n"
                f"Total Equity: <b>{format_currency(balance + portfolio_risk.get('total_unrealized_pnl', 0))}</b>\n"
                f"Unrealized P&L: <b>{get_emoji_for_pnl(portfolio_risk.get('total_unrealized_pnl', 0))} {format_currency(portfolio_risk.get('total_unrealized_pnl', 0))}</b>\n\n"
                f"📊 <b>Risk Metrics:</b>\n"
                f"Risk Exposure: <b>{format_percentage(portfolio_risk.get('total_risk_percentage', 0))}</b>\n"
                f"Open Positions: <b>{portfolio_risk.get('total_positions', 0)}</b>\n"
                f"Risk Status: <b>{portfolio_risk.get('risk_status', 'UNKNOWN')}</b>"
            )
            
            await update.message.reply_text(
                balance_text,
                parse_mode=ParseMode.HTML
            )
            
        except Exception as e:
            self.logger.error(f"Error in balance command: {e}")
            await update.message.reply_text("❌ Error retrieving balance.")
    
    async def positions_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /positions command"""
        try:
            await self._show_open_positions(update, edit_message=False)
        except Exception as e:
            self.logger.error(f"Error in positions command: {e}")
            await update.message.reply_text("❌ Error retrieving positions.")
    
    async def emergency_stop_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop command - Emergency stop"""
        try:
            # Stop the strategy
            await self.strategy.stop()
            
            # Close all positions
            open_positions = self.db_manager.get_open_positions()
            
            for position in open_positions:
                try:
                    # Place market order to close position
                    order_side = 'SELL' if position.side.value == 'BUY' else 'BUY'
                    
                    await self.binance_client.place_market_order(
                        symbol=position.symbol,
                        side=order_side,
                        quantity=position.remaining_quantity
                    )
                    
                    # Close position in database
                    current_price = await self.binance_client.get_ticker_price(position.symbol)
                    if current_price:
                        self.db_manager.close_position(
                            position_id=position.id,
                            exit_price=current_price,
                            quantity=position.remaining_quantity,
                            exit_reason="Emergency stop"
                        )
                        
                except Exception as pos_error:
                    self.logger.error(f"Error closing position {position.id}: {pos_error}")
            
            stop_text = (
                "🛑 <b>EMERGENCY STOP EXECUTED</b>\n\n"
                f"✅ Trading strategy stopped\n"
                f"✅ Attempted to close {len(open_positions)} open positions\n\n"
                "⚠️ Please verify all positions are closed manually if needed."
            )
            
            await update.message.reply_text(
                stop_text,
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.main_menu()
            )
            
            self.logger.warning(f"Emergency stop executed by user {update.effective_user.id}")
            
        except Exception as e:
            self.logger.error(f"Error in emergency stop: {e}")
            await update.message.reply_text("❌ Error executing emergency stop.")
    
    # Callback Query Handlers
    async def callback_query_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle all callback queries"""
        try:
            query = update.callback_query
            await query.answer()
            
            callback_data = query.data
            user_id = update.effective_user.id
            
            # Update user activity
            if user_id in self.user_sessions:
                self.user_sessions[user_id]['last_activity'] = datetime.now(pytz.UTC)
            
            # Route callback to appropriate handler
            if callback_data == "noop":
                return
            elif callback_data == "main_menu":
                await self._show_main_menu(update)
            elif callback_data == "start_trading":
                await self._start_trading(update)
            elif callback_data == "stop_trading":
                await self._stop_trading(update)
            elif callback_data == "portfolio_status":
                await self._show_portfolio_status(update)
            elif callback_data == "open_positions":
                await self._show_open_positions(update)
            elif callback_data == "signals_analysis":
                await self._show_signals_analysis(update)
            elif callback_data == "backtesting_menu":
                await self._show_backtesting_menu(update)
            elif callback_data == "settings_menu":
                await self._show_settings_menu(update)
            elif callback_data == "performance_stats":
                await self._show_performance_stats(update)
            elif callback_data == "emergency_stop":
                await self._emergency_stop_dialog(update)
            elif callback_data == "help_menu":
                await self._show_help_menu(update)
            elif callback_data.startswith("settings_"):
                await self._handle_settings_callback(update, callback_data)
            elif callback_data.startswith("backtest_"):
                await self._handle_backtest_callback(update, callback_data)
            elif callback_data.startswith("position_"):
                await self._handle_position_callback(update, callback_data)
            elif callback_data.startswith("risk_"):
                await self._handle_risk_callback(update, callback_data)
            elif callback_data.startswith("signals_"):
                await self._handle_signals_callback(update, callback_data)
            else:
                try:
                    # Try to parse as JSON for complex callbacks
                    parsed_data = json.loads(callback_data)
                    await self._handle_json_callback(update, parsed_data)
                except json.JSONDecodeError:
                    self.logger.warning(f"Unknown callback data: {callback_data}")
                    await query.edit_message_text("❌ Unknown action. Please try again.")
            
        except Exception as e:
            self.logger.error(f"Error handling callback query: {e}")
            await query.edit_message_text("❌ An error occurred. Please try again.")
    
    # Private Handler Methods
    async def _show_main_menu(self, update: Update):
        """Show main menu"""
        status_text = await self._generate_status_message()
        
        await update.callback_query.edit_message_text(
            status_text,
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.main_menu()
        )
    
    async def _start_trading(self, update: Update):
        """Start trading strategy"""
        try:
            if self.strategy.is_running:
                await update.callback_query.edit_message_text(
                    "⚠️ Trading strategy is already running!",
                    reply_markup=self.keyboards.main_menu()
                )
                return
            
            # Start strategy in background
            asyncio.create_task(self.strategy.start())
            
            await update.callback_query.edit_message_text(
                "🚀 <b>Trading Started!</b>\n\n"
                f"✅ Strategy: Scalping\n"
                f"📊 Symbols: {len(self.config.trading.DEFAULT_SYMBOLS)}\n"
                f"⚖️ Risk per Trade: {self.config.trading.RISK_PER_TRADE * 100:.1f}%\n"
                f"🌍 Environment: {'Testnet' if self.config.USE_TESTNET else 'Live'}\n\n"
                "The bot will now monitor markets and execute trades based on signals.",
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.trading_controls()
            )
            
        except Exception as e:
            self.logger.error(f"Error starting trading: {e}")
            await update.callback_query.edit_message_text(
                "❌ Error starting trading. Please check logs.",
                reply_markup=self.keyboards.main_menu()
            )
    
    async def _stop_trading(self, update: Update):
        """Stop trading strategy"""
        try:
            await self.strategy.stop()
            
            performance = self.strategy.get_performance_summary()
            
            stop_text = (
                "🛑 <b>Trading Stopped</b>\n\n"
                f"📊 <b>Session Summary:</b>\n"
                f"Total Signals: <b>{performance.get('total_signals', 0)}</b>\n"
                f"Executed Trades: <b>{performance.get('executed_signals', 0)}</b>\n"
                f"Active Positions: <b>{performance.get('active_positions', 0)}</b>\n"
                f"Total P&L: <b>{get_emoji_for_pnl(performance.get('total_pnl', 0))} {format_currency(performance.get('total_pnl', 0))}</b>\n"
                f"Win Rate: <b>{format_percentage(performance.get('win_rate', 0))}</b>"
            )
            
            await update.callback_query.edit_message_text(
                stop_text,
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.main_menu()
            )
            
        except Exception as e:
            self.logger.error(f"Error stopping trading: {e}")
            await update.callback_query.edit_message_text(
                "❌ Error stopping trading.",
                reply_markup=self.keyboards.main_menu()
            )
    
    async def _show_portfolio_status(self, update: Update):
        """Show portfolio status"""
        try:
            # Get current balance
            balance = await self.binance_client.get_balance("USDT")
            
            # Get portfolio risk
            portfolio_risk = await self.risk_manager.assess_portfolio_risk()
            
            # Get strategy performance
            performance = self.strategy.get_performance_summary()
            
            status_text = (
                f"📊 <b>Portfolio Status</b>\n"
                f"<i>{format_datetime(datetime.now(pytz.UTC))}</i>\n\n"
                f"💰 <b>Balance:</b> {format_currency(balance or 0)}\n"
                f"📈 <b>Unrealized P&L:</b> {get_emoji_for_pnl(portfolio_risk.get('total_unrealized_pnl', 0))} {format_currency(portfolio_risk.get('total_unrealized_pnl', 0))}\n"
                f"🎯 <b>Open Positions:</b> {portfolio_risk.get('total_positions', 0)}\n"
                f"⚖️ <b>Risk Exposure:</b> {format_percentage(portfolio_risk.get('total_risk_percentage', 0))}\n"
                f"🔄 <b>Risk Status:</b> {portfolio_risk.get('risk_status', 'UNKNOWN')}\n\n"
                f"📊 <b>Strategy Performance:</b>\n"
                f"Total Signals: {performance.get('total_signals', 0)}\n"
                f"Executed: {performance.get('executed_signals', 0)}\n"
                f"Win Rate: {format_percentage(performance.get('win_rate', 0))}\n"
                f"Strategy: {'🟢 Running' if performance.get('is_running', False) else '🔴 Stopped'}"
            )
            
            await update.callback_query.edit_message_text(
                status_text,
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.main_menu()
            )
            
        except Exception as e:
            self.logger.error(f"Error showing portfolio status: {e}")
            await update.callback_query.edit_message_text("❌ Error loading portfolio status.")
    
    async def _show_open_positions(self, update: Update, edit_message: bool = True):
        """Show open positions"""
        try:
            open_positions = self.db_manager.get_open_positions()
            
            if not open_positions:
                text = (
                    "📊 <b>Open Positions</b>\n\n"
                    "No open positions at the moment.\n\n"
                    "💡 Positions will appear here when the strategy opens new trades."
                )
                
                if edit_message:
                    await update.callback_query.edit_message_text(
                        text,
                        parse_mode=ParseMode.HTML,
                        reply_markup=self.keyboards.main_menu()
                    )
                else:
                    await update.message.reply_text(
                        text,
                        parse_mode=ParseMode.HTML,
                        reply_markup=self.keyboards.main_menu()
                    )
                return
            
            # Calculate total P&L
            total_pnl = sum(pos.unrealized_pnl for pos in open_positions)
            
            positions_text = (
                f"📊 <b>Open Positions ({len(open_positions)})</b>\n\n"
                f"💰 <b>Total Unrealized P&L:</b> {get_emoji_for_pnl(total_pnl)} {format_currency(total_pnl)}\n\n"
            )
            
            for i, position in enumerate(open_positions[:5], 1):  # Show max 5 positions
                pnl_emoji = get_emoji_for_pnl(position.unrealized_pnl)
                pnl_pct = (position.unrealized_pnl / (position.entry_price * position.remaining_quantity)) * 100
                
                positions_text += (
                    f"<b>{i}. {position.symbol}</b>\n"
                    f"   {position.side.value} | Qty: {format_number(position.remaining_quantity)}\n"
                    f"   Entry: {format_number(position.entry_price)}\n"
                    f"   P&L: {pnl_emoji} {format_currency(position.unrealized_pnl)} ({format_percentage(pnl_pct)})\n"
                    f"   Age: {self._format_duration(datetime.now(pytz.UTC) - position.created_at)}\n\n"
                )
            
            if len(open_positions) > 5:
                positions_text += f"... and {len(open_positions) - 5} more positions\n\n"
            
            # Create keyboard with position management options
            keyboard = [
                [
                    InlineKeyboardButton("🔄 Refresh", callback_data="open_positions"),
                    InlineKeyboardButton("⚠️ Close All", callback_data="confirm_close_all")
                ],
                [
                    InlineKeyboardButton("📊 Risk Analysis", callback_data="risk_overview"),
                    InlineKeyboardButton("📈 P&L Chart", callback_data="pnl_chart")
                ],
                [
                    InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
                ]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            if edit_message:
                await update.callback_query.edit_message_text(
                    positions_text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=reply_markup
                )
            else:
                await update.message.reply_text(
                    positions_text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=reply_markup
                )
                
        except Exception as e:
            self.logger.error(f"Error showing open positions: {e}")
            error_text = "❌ Error loading positions."
            
            if edit_message:
                await update.callback_query.edit_message_text(error_text)
            else:
                await update.message.reply_text(error_text)
    
    async def _show_signals_analysis(self, update: Update):
        """Show signals analysis menu"""
        await update.callback_query.edit_message_text(
            "📈 <b>Signal Analysis</b>\n\n"
            "Choose analysis type:",
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.signal_analysis_menu()
        )
    
    async def _show_backtesting_menu(self, update: Update):
        """Show backtesting menu"""
        await update.callback_query.edit_message_text(
            "📋 <b>Backtesting Engine</b>\n\n"
            "Test your strategy against historical data:\n\n"
            "• Run new backtests\n"
            "• View previous results\n"
            "• Compare strategies\n"
            "• Export reports",
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.backtesting_menu()
        )
    
    async def _show_settings_menu(self, update: Update):
        """Show settings menu"""
        env_text = "Testnet" if self.config.USE_TESTNET else "🔴 Live Trading"
        
        settings_text = (
            f"⚙️ <b>Bot Settings</b>\n\n"
            f"🌍 <b>Environment:</b> {env_text}\n"
            f"🏷️ <b>Active Symbols:</b> {len(self.config.trading.DEFAULT_SYMBOLS)}\n"
            f"⚖️ <b>Risk per Trade:</b> {self.config.trading.RISK_PER_TRADE * 100:.1f}%\n"
            f"📢 <b>Max Positions:</b> {self.config.trading.MAX_DAILY_TRADES}\n"
            f"🎯 <b>Stop Loss:</b> {self.config.trading.STOP_LOSS_PCT * 100:.1f}%\n"
            f"🏆 <b>Take Profit:</b> {self.config.trading.TAKE_PROFIT_PCT * 100:.1f}%\n\n"
            "Configure your trading parameters:"
        )
        
        await update.callback_query.edit_message_text(
            settings_text,
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.settings_menu()
        )
    
    async def _show_performance_stats(self, update: Update):
        """Show performance statistics"""
        try:
            # Get trading statistics
            stats = self.db_manager.get_trading_statistics()
            
            performance_text = (
                f"📊 <b>Performance Statistics</b>\n"
                f"<i>{format_datetime(datetime.now(pytz.UTC))}</i>\n\n"
                f"📈 <b>Trading Activity:</b>\n"
                f"Total Trades: <b>{stats.get('total_trades', 0)}</b>\n"
                f"Winning Trades: <b>{stats.get('winning_positions', 0)}</b>\n"
                f"Losing Trades: <b>{stats.get('losing_positions', 0)}</b>\n"
                f"Win Rate: <b>{format_percentage(stats.get('win_rate', 0))}</b>\n\n"
                f"💰 <b>Financial Metrics:</b>\n"
                f"Total P&L: <b>{get_emoji_for_pnl(stats.get('total_pnl', 0))} {format_currency(stats.get('total_pnl', 0))}</b>\n"
                f"Profit Factor: <b>{stats.get('profit_factor', 0):.2f}</b>\n"
                f"Average Win: <b>{format_currency(stats.get('avg_win', 0))}</b>\n"
                f"Average Loss: <b>{format_currency(stats.get('avg_loss', 0))}</b>\n"
                f"Largest Win: <b>{format_currency(stats.get('largest_win', 0))}</b>\n"
                f"Largest Loss: <b>{format_currency(stats.get('largest_loss', 0))}</b>\n\n"
                f"⚖️ <b>Risk Metrics:</b>\n"
                f"Max Drawdown: <b>{format_percentage(abs(stats.get('max_drawdown', 0)) / 10000 * 100)}</b>\n"
                f"Total Volume: <b>{format_currency(stats.get('total_volume', 0))}</b>\n"
                f"Total Commission: <b>{format_currency(stats.get('total_commission', 0))}</b>"
            )
            
            await update.callback_query.edit_message_text(
                performance_text,
                parse_mode=ParseMode.HTML,
                reply_markup=self.keyboards.performance_menu()
            )
            
        except Exception as e:
            self.logger.error(f"Error showing performance stats: {e}")
            await update.callback_query.edit_message_text(
                "❌ Error loading performance statistics.",
                reply_markup=self.keyboards.main_menu()
            )
    
    # Helper Methods
    async def _generate_status_message(self) -> str:
        """Generate current status message"""
        try:
            # Get basic info
            balance = await self.binance_client.get_balance("USDT")
            performance = self.strategy.get_performance_summary()
            
            # Get time info
            current_time = datetime.now(pytz.UTC)
            
            status_text = (
                f"🤖 <b>Crypto Trading Bot</b>\n"
                f"<i>{format_datetime(current_time)}</i>\n\n"
                f"🌍 <b>Environment:</b> {'🧪 Testnet' if self.config.USE_TESTNET else '🔴 Live Trading'}\n"
                f"💰 <b>Balance:</b> {format_currency(balance or 0)}\n"
                f"🔄 <b>Strategy:</b> {'🟢 Running' if performance.get('is_running', False) else '🔴 Stopped'}\n"
                f"🎯 <b>Open Positions:</b> {performance.get('active_positions', 0)}\n"
                f"📊 <b>Today's P&L:</b> {get_emoji_for_pnl(performance.get('total_pnl', 0))} {format_currency(performance.get('total_pnl', 0))}\n\n"
                "Use the menu below to manage your trading:"
            )
            
            return status_text
            
        except Exception as e:
            self.logger.error(f"Error generating status message: {e}")
            return "❌ Error loading status information."
    
    def _format_duration(self, duration: timedelta) -> str:
        """Format duration in human readable format"""
        total_seconds = int(duration.total_seconds())
        
        if total_seconds < 60:
            return f"{total_seconds}s"
        elif total_seconds < 3600:
            return f"{total_seconds // 60}m"
        elif total_seconds < 86400:
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            return f"{hours}h {minutes}m"
        else:
            days = total_seconds // 86400
            hours = (total_seconds % 86400) // 3600
            return f"{days}d {hours}h"
    
    # Placeholder methods for complex handlers
    async def _handle_settings_callback(self, update: Update, callback_data: str):
        """Handle settings-related callbacks"""
        await update.callback_query.edit_message_text(
            f"⚙️ Settings feature: {callback_data}\n\n"
            "This feature is under development.",
            reply_markup=self.keyboards.settings_menu()
        )
    
    async def _handle_backtest_callback(self, update: Update, callback_data: str):
        """Handle backtest-related callbacks"""
        await update.callback_query.edit_message_text(
            f"📋 Backtest feature: {callback_data}\n\n"
            "This feature is under development.",
            reply_markup=self.keyboards.backtesting_menu()
        )
    
    async def _handle_position_callback(self, update: Update, callback_data: str):
        """Handle position-related callbacks"""
        await update.callback_query.edit_message_text(
            f"📊 Position feature: {callback_data}\n\n"
            "This feature is under development.",
            reply_markup=self.keyboards.main_menu()
        )
    
    async def _handle_risk_callback(self, update: Update, callback_data: str):
        """Handle risk-related callbacks"""
        await update.callback_query.edit_message_text(
            f"⚖️ Risk feature: {callback_data}\n\n"
            "This feature is under development.",
            reply_markup=self.keyboards.main_menu()
        )
    
    async def _handle_signals_callback(self, update: Update, callback_data: str):
        """Handle signals-related callbacks"""
        if callback_data == "signals_all":
            recent_signals = self.strategy.get_recent_signals(limit=5)
            
            if not recent_signals:
                text = "📈 No recent signals found."
            else:
                text = "📈 <b>Recent Signals (Last 5):</b>\n\n"
                for signal in recent_signals:
                    signal_emoji = "🟢" if signal.get('signal') == SignalType.BUY else "🔴" if signal.get('signal') == SignalType.SELL else "⚪"
                    confidence_pct = signal.get('confidence', 0) * 100
                    
                    text += (
                        f"{signal_emoji} <b>{signal.get('symbol', 'Unknown')}</b>\n"
                        f"   Signal: {signal.get('signal', 'HOLD').value}\n"
                        f"   Confidence: {confidence_pct:.1f}%\n"
                        f"   Price: {format_number(signal.get('entry_price', 0))}\n\n"
                    )
        else:
            text = f"📈 Signal feature: {callback_data}\n\nThis feature is under development."
        
        await update.callback_query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.signal_analysis_menu()
        )
    
    async def _handle_json_callback(self, update: Update, data: Dict[str, Any]):
        """Handle JSON-encoded callbacks"""
        action = data.get('action')
        
        if action == "toggle_symbol":
            # Handle symbol toggle
            pass
        elif action == "symbol_page":
            # Handle symbol pagination
            pass
        else:
            await update.callback_query.edit_message_text(
                f"Unknown JSON action: {action}",
                reply_markup=self.keyboards.main_menu()
            )
    
    async def _emergency_stop_dialog(self, update: Update):
        """Show emergency stop confirmation dialog"""
        keyboard = [
            [
                InlineKeyboardButton("⚠️ CONFIRM EMERGENCY STOP", callback_data="confirm_emergency_stop"),
            ],
            [
                InlineKeyboardButton("❌ Cancel", callback_data="main_menu")
            ]
        ]
        
        await update.callback_query.edit_message_text(
            "🚨 <b>EMERGENCY STOP</b>\n\n"
            "This will:\n"
            "• Stop all trading immediately\n"
            "• Close all open positions\n"
            "• Cancel pending orders\n\n"
            "⚠️ <b>This action cannot be undone!</b>\n\n"
            "Are you sure you want to continue?",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    async def _show_help_menu(self, update: Update):
        """Show help menu"""
        help_text = (
            "ℹ️ <b>Help & Information</b>\n\n"
            "Welcome to the Crypto Trading Bot help section!\n\n"
            "📚 <b>Available Topics:</b>\n"
            "• Getting started with the bot\n"
            "• Understanding trading signals\n"
            "• Risk management principles\n"
            "• Bot commands and features\n"
            "• Troubleshooting common issues\n"
            "• Contact support\n\n"
            "Select a topic below to learn more:"
        )
        
        await update.callback_query.edit_message_text(
            help_text,
            parse_mode=ParseMode.HTML,
            reply_markup=self.keyboards.help_menu()
        )