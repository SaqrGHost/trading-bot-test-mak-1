"""
Telegram Bot Keyboards
Interactive inline keyboards for bot navigation and controls
"""

from typing import List, Dict, Any, Optional
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import json

class BotKeyboards:
    """Telegram bot keyboard layouts"""
    
    @staticmethod
    def main_menu() -> InlineKeyboardMarkup:
        """Main menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("🚀 Start Trading", callback_data="start_trading"),
                InlineKeyboardButton("🛑 Stop Trading", callback_data="stop_trading")
            ],
            [
                InlineKeyboardButton("📊 Portfolio Status", callback_data="portfolio_status"),
                InlineKeyboardButton("💹 Open Positions", callback_data="open_positions")
            ],
            [
                InlineKeyboardButton("📈 Signals Analysis", callback_data="signals_analysis"),
                InlineKeyboardButton("📋 Backtesting", callback_data="backtesting_menu")
            ],
            [
                InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu"),
                InlineKeyboardButton("📊 Performance", callback_data="performance_stats")
            ],
            [
                InlineKeyboardButton("❌ Emergency Stop", callback_data="emergency_stop"),
                InlineKeyboardButton("ℹ️ Help", callback_data="help_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def trading_controls() -> InlineKeyboardMarkup:
        """Trading controls keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("▶️ Start Auto-Trading", callback_data="start_auto_trading"),
                InlineKeyboardButton("⏸️ Pause Trading", callback_data="pause_trading")
            ],
            [
                InlineKeyboardButton("🎯 Manual Signal", callback_data="manual_signal"),
                InlineKeyboardButton("🔄 Refresh Status", callback_data="refresh_trading_status")
            ],
            [
                InlineKeyboardButton("⚠️ Close All Positions", callback_data="close_all_positions"),
                InlineKeyboardButton("📊 Risk Overview", callback_data="risk_overview")
            ],
            [
                InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def settings_menu() -> InlineKeyboardMarkup:
        """Settings menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("🏷️ Trading Symbols", callback_data="settings_symbols"),
                InlineKeyboardButton("⚖️ Risk Settings", callback_data="settings_risk")
            ],
            [
                InlineKeyboardButton("🌐 Testnet/Live", callback_data="settings_environment"),
                InlineKeyboardButton("📊 Strategy Config", callback_data="settings_strategy")
            ],
            [
                InlineKeyboardButton("🔔 Notifications", callback_data="settings_notifications"),
                InlineKeyboardButton("📝 Logs Level", callback_data="settings_logging")
            ],
            [
                InlineKeyboardButton("💾 Export Settings", callback_data="export_settings"),
                InlineKeyboardButton("📁 Import Settings", callback_data="import_settings")
            ],
            [
                InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def symbol_selection(symbols: List[str], active_symbols: List[str], page: int = 0, per_page: int = 8) -> InlineKeyboardMarkup:
        """Symbol selection keyboard with pagination"""
        keyboard = []
        
        # Calculate pagination
        start_idx = page * per_page
        end_idx = start_idx + per_page
        page_symbols = symbols[start_idx:end_idx]
        
        # Add symbol buttons (2 per row)
        for i in range(0, len(page_symbols), 2):
            row = []
            for j in range(2):
                if i + j < len(page_symbols):
                    symbol = page_symbols[i + j]
                    status = "✅" if symbol in active_symbols else "❌"
                    callback_data = json.dumps({
                        "action": "toggle_symbol",
                        "symbol": symbol,
                        "page": page
                    })
                    row.append(InlineKeyboardButton(
                        f"{status} {symbol}", 
                        callback_data=callback_data
                    ))
            keyboard.append(row)
        
        # Pagination buttons
        nav_row = []
        total_pages = (len(symbols) + per_page - 1) // per_page
        
        if page > 0:
            nav_row.append(InlineKeyboardButton(
                "⬅️ Previous", 
                callback_data=json.dumps({"action": "symbol_page", "page": page - 1})
            ))
        
        nav_row.append(InlineKeyboardButton(
            f"📄 {page + 1}/{total_pages}",
            callback_data="noop"
        ))
        
        if page < total_pages - 1:
            nav_row.append(InlineKeyboardButton(
                "➡️ Next", 
                callback_data=json.dumps({"action": "symbol_page", "page": page + 1})
            ))
        
        if nav_row:
            keyboard.append(nav_row)
        
        # Control buttons
        keyboard.extend([
            [
                InlineKeyboardButton("✅ Select All", callback_data=json.dumps({"action": "select_all_symbols", "page": page})),
                InlineKeyboardButton("❌ Deselect All", callback_data=json.dumps({"action": "deselect_all_symbols", "page": page}))
            ],
            [
                InlineKeyboardButton("💾 Save Changes", callback_data="save_symbol_settings"),
                InlineKeyboardButton("🔙 Back", callback_data="settings_menu")
            ]
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def risk_settings() -> InlineKeyboardMarkup:
        """Risk settings keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("📊 Risk Per Trade", callback_data="risk_per_trade"),
                InlineKeyboardButton("📅 Daily Loss Limit", callback_data="daily_loss_limit")
            ],
            [
                InlineKeyboardButton("🎯 Stop Loss %", callback_data="stop_loss_percentage"),
                InlineKeyboardButton("🏆 Take Profit %", callback_data="take_profit_percentage")
            ],
            [
                InlineKeyboardButton("🔢 Max Positions", callback_data="max_positions"),
                InlineKeyboardButton("💰 Min Trade Amount", callback_data="min_trade_amount")
            ],
            [
                InlineKeyboardButton("⚡ Leverage", callback_data="leverage_setting"),
                InlineKeyboardButton("🔄 Reset to Default", callback_data="reset_risk_settings")
            ],
            [
                InlineKeyboardButton("🔙 Back to Settings", callback_data="settings_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def backtesting_menu() -> InlineKeyboardMarkup:
        """Backtesting menu keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("🚀 Run New Backtest", callback_data="run_backtest"),
                InlineKeyboardButton("📊 View Results", callback_data="backtest_results")
            ],
            [
                InlineKeyboardButton("📈 Quick Backtest", callback_data="quick_backtest"),
                InlineKeyboardButton("🔍 Custom Backtest", callback_data="custom_backtest")
            ],
            [
                InlineKeyboardButton("📁 Export Results", callback_data="export_backtest"),
                InlineKeyboardButton("📊 Compare Results", callback_data="compare_backtests")
            ],
            [
                InlineKeyboardButton("🗑️ Delete Results", callback_data="delete_backtest"),
                InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def backtest_timeframes() -> InlineKeyboardMarkup:
        """Backtest timeframe selection"""
        keyboard = [
            [
                InlineKeyboardButton("📅 Last 7 Days", callback_data="backtest_7d"),
                InlineKeyboardButton("📅 Last 30 Days", callback_data="backtest_30d")
            ],
            [
                InlineKeyboardButton("📅 Last 3 Months", callback_data="backtest_3m"),
                InlineKeyboardButton("📅 Last 6 Months", callback_data="backtest_6m")
            ],
            [
                InlineKeyboardButton("📅 Last Year", callback_data="backtest_1y"),
                InlineKeyboardButton("🎯 Custom Range", callback_data="backtest_custom")
            ],
            [
                InlineKeyboardButton("🔙 Back", callback_data="backtesting_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def position_management(position_id: int) -> InlineKeyboardMarkup:
        """Individual position management keyboard"""
        keyboard = [
            [
                InlineKeyboardButton("📊 Position Details", callback_data=f"position_details_{position_id}"),
                InlineKeyboardButton("📈 Update P&L", callback_data=f"update_pnl_{position_id}")
            ],
            [
                InlineKeyboardButton("🎯 Modify Stop Loss", callback_data=f"modify_sl_{position_id}"),
                InlineKeyboardButton("🏆 Modify Take Profit", callback_data=f"modify_tp_{position_id}")
            ],
            [
                InlineKeyboardButton("⚠️ Close Position", callback_data=f"close_position_{position_id}"),
                InlineKeyboardButton("📊 Position Chart", callback_data=f"position_chart_{position_id}")
            ],
            [
                InlineKeyboardButton("🔙 Back to Positions", callback_data="open_positions")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def confirmation_dialog(action: str, data: Dict[str, Any]) -> InlineKeyboardMarkup:
        """Generic confirmation dialog"""
        confirm_data = json.dumps({"action": f"confirm_{action}", **data})
        cancel_data = json.dumps({"action": "cancel", "original": action})
        
        keyboard = [
            [
                InlineKeyboardButton("✅ Confirm", callback_data=confirm_data),
                InlineKeyboardButton("❌ Cancel", callback_data=cancel_data)
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def pagination_keyboard(
        callback_prefix: str,
        current_page: int,
        total_pages: int,
        additional_data: Optional[Dict] = None
    ) -> List[InlineKeyboardButton]:
        """Generate pagination buttons"""
        buttons = []
        data_base = additional_data or {}
        
        if current_page > 0:
            prev_data = json.dumps({
                "action": f"{callback_prefix}_page",
                "page": current_page - 1,
                **data_base
            })
            buttons.append(InlineKeyboardButton("⬅️ Previous", callback_data=prev_data))
        
        # Page indicator
        buttons.append(InlineKeyboardButton(
            f"📄 {current_page + 1}/{total_pages}",
            callback_data="noop"
        ))
        
        if current_page < total_pages - 1:
            next_data = json.dumps({
                "action": f"{callback_prefix}_page",
                "page": current_page + 1,
                **data_base
            })
            buttons.append(InlineKeyboardButton("➡️ Next", callback_data=next_data))
        
        return buttons
    
    @staticmethod
    def signal_analysis_menu() -> InlineKeyboardMarkup:
        """Signal analysis menu"""
        keyboard = [
            [
                InlineKeyboardButton("📊 All Symbols", callback_data="signals_all"),
                InlineKeyboardButton("🎯 Specific Symbol", callback_data="signals_symbol")
            ],
            [
                InlineKeyboardButton("⏱️ Last Hour", callback_data="signals_1h"),
                InlineKeyboardButton("📅 Last Day", callback_data="signals_24h")
            ],
            [
                InlineKeyboardButton("📈 Strong Signals Only", callback_data="signals_strong"),
                InlineKeyboardButton("🔄 Refresh Analysis", callback_data="signals_refresh")
            ],
            [
                InlineKeyboardButton("📁 Export Signals", callback_data="export_signals"),
                InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def environment_toggle(current_env: str) -> InlineKeyboardMarkup:
        """Environment toggle keyboard"""
        is_testnet = current_env == "testnet"
        
        keyboard = [
            [
                InlineKeyboardButton(
                    "🧪 Testnet " + ("✅" if is_testnet else "❌"),
                    callback_data="env_testnet"
                ),
                InlineKeyboardButton(
                    "🔴 Live Trading " + ("✅" if not is_testnet else "❌"),
                    callback_data="env_live"
                )
            ],
            [
                InlineKeyboardButton("⚠️ Switch Environment", callback_data="confirm_env_switch"),
                InlineKeyboardButton("🔄 Restart Bot", callback_data="restart_bot")
            ],
            [
                InlineKeyboardButton("🔙 Back to Settings", callback_data="settings_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def performance_menu() -> InlineKeyboardMarkup:
        """Performance analysis menu"""
        keyboard = [
            [
                InlineKeyboardButton("📊 Today's Performance", callback_data="performance_today"),
                InlineKeyboardButton("📅 Weekly Summary", callback_data="performance_week")
            ],
            [
                InlineKeyboardButton("📈 Monthly Report", callback_data="performance_month"),
                InlineKeyboardButton("📊 All Time Stats", callback_data="performance_all")
            ],
            [
                InlineKeyboardButton("📁 Export Report", callback_data="export_performance"),
                InlineKeyboardButton("📊 Visual Charts", callback_data="performance_charts")
            ],
            [
                InlineKeyboardButton("🔄 Refresh Stats", callback_data="refresh_performance"),
                InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def help_menu() -> InlineKeyboardMarkup:
        """Help and information menu"""
        keyboard = [
            [
                InlineKeyboardButton("🚀 Getting Started", callback_data="help_getting_started"),
                InlineKeyboardButton("📊 Understanding Signals", callback_data="help_signals")
            ],
            [
                InlineKeyboardButton("⚖️ Risk Management", callback_data="help_risk"),
                InlineKeyboardButton("🔧 Bot Commands", callback_data="help_commands")
            ],
            [
                InlineKeyboardButton("🐛 Troubleshooting", callback_data="help_troubleshooting"),
                InlineKeyboardButton("📞 Support", callback_data="help_support")
            ],
            [
                InlineKeyboardButton("📋 FAQ", callback_data="help_faq"),
                InlineKeyboardButton("🔙 Back to Main", callback_data="main_menu")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def quick_actions() -> InlineKeyboardMarkup:
        """Quick action buttons for fast access"""
        keyboard = [
            [
                InlineKeyboardButton("⚡ Quick Status", callback_data="quick_status"),
                InlineKeyboardButton("💰 Balance Check", callback_data="quick_balance")
            ],
            [
                InlineKeyboardButton("📊 Last Signal", callback_data="quick_last_signal"),
                InlineKeyboardButton("🎯 Manual Trade", callback_data="quick_manual_trade")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def numeric_input_keyboard(callback_prefix: str, current_value: Optional[float] = None) -> InlineKeyboardMarkup:
        """Numeric input keyboard for values"""
        keyboard = []
        
        # Number pad
        for i in range(3):
            row = []
            for j in range(3):
                num = i * 3 + j + 1
                row.append(InlineKeyboardButton(
                    str(num),
                    callback_data=f"{callback_prefix}_num_{num}"
                ))
            keyboard.append(row)
        
        # Bottom row with 0, decimal point, backspace
        keyboard.append([
            InlineKeyboardButton(".", callback_data=f"{callback_prefix}_num_dot"),
            InlineKeyboardButton("0", callback_data=f"{callback_prefix}_num_0"),
            InlineKeyboardButton("⬅️", callback_data=f"{callback_prefix}_backspace")
        ])
        
        # Control buttons
        keyboard.extend([
            [
                InlineKeyboardButton("🗑️ Clear", callback_data=f"{callback_prefix}_clear"),
                InlineKeyboardButton("✅ Confirm", callback_data=f"{callback_prefix}_confirm")
            ],
            [
                InlineKeyboardButton("❌ Cancel", callback_data=f"{callback_prefix}_cancel")
            ]
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def boolean_choice(true_text: str, false_text: str, callback_prefix: str) -> InlineKeyboardMarkup:
        """Boolean choice keyboard"""
        keyboard = [
            [
                InlineKeyboardButton(true_text, callback_data=f"{callback_prefix}_true"),
                InlineKeyboardButton(false_text, callback_data=f"{callback_prefix}_false")
            ],
            [
                InlineKeyboardButton("❌ Cancel", callback_data=f"{callback_prefix}_cancel")
            ]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def symbol_quick_select(symbols: List[str]) -> InlineKeyboardMarkup:
        """Quick symbol selection for analysis"""
        keyboard = []
        
        # Add symbols in rows of 2
        for i in range(0, len(symbols[:10]), 2):  # Limit to first 10 symbols
            row = []
            for j in range(2):
                if i + j < len(symbols):
                    symbol = symbols[i + j]
                    row.append(InlineKeyboardButton(
                        symbol.replace('USDT', ''),
                        callback_data=f"analyze_symbol_{symbol}"
                    ))
            keyboard.append(row)
        
        keyboard.append([
            InlineKeyboardButton("📋 All Symbols", callback_data="analyze_all_symbols"),
            InlineKeyboardButton("🔙 Back", callback_data="signals_analysis")
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def create_dynamic_menu(
        items: List[Dict[str, str]], 
        callback_prefix: str,
        back_callback: str = "main_menu",
        items_per_row: int = 2
    ) -> InlineKeyboardMarkup:
        """Create dynamic menu from list of items"""
        keyboard = []
        
        # Add items
        for i in range(0, len(items), items_per_row):
            row = []
            for j in range(items_per_row):
                if i + j < len(items):
                    item = items[i + j]
                    row.append(InlineKeyboardButton(
                        item['text'],
                        callback_data=f"{callback_prefix}_{item['value']}"
                    ))
            keyboard.append(row)
        
        # Add back button
        keyboard.append([
            InlineKeyboardButton("🔙 Back", callback_data=back_callback)
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def empty_keyboard() -> InlineKeyboardMarkup:
        """Empty keyboard (for removing keyboards)"""
        return InlineKeyboardMarkup([])
    
    @staticmethod
    def noop_keyboard() -> InlineKeyboardMarkup:
        """No-operation keyboard with single button"""
        return InlineKeyboardMarkup([[
            InlineKeyboardButton("✨ Updated", callback_data="noop")
        ]])