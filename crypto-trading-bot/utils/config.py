"""
Configuration Manager
Handles environment variables and application settings
"""

import os
from typing import List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

@dataclass
class TradingConfig:
    """Trading configuration parameters"""
    DEFAULT_SYMBOLS: List[str]
    LEVERAGE: float
    RISK_PER_TRADE: float
    MAX_DAILY_TRADES: int
    MAX_DAILY_LOSS: float
    STOP_LOSS_PCT: float
    TAKE_PROFIT_PCT: float
    MIN_TRADE_AMOUNT: float

@dataclass
class StrategyConfig:
    """Strategy configuration parameters"""
    TIMEFRAMES: List[str]
    EMA_FAST: int
    EMA_SLOW: int
    RSI_PERIOD: int
    RSI_OVERBOUGHT: int
    RSI_OVERSOLD: int
    MACD_FAST: int
    MACD_SLOW: int
    MACD_SIGNAL: int
    BOLLINGER_PERIOD: int
    BOLLINGER_STD: float
    ATR_PERIOD: int
    VOLUME_THRESHOLD: float

class Config:
    """Main configuration class"""
    
    def __init__(self):
        # Telegram Bot Configuration
        self.TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
        self.AUTHORIZED_USERS = self._parse_authorized_users()
        
        # Binance API Configuration
        self.BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
        self.BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY')
        self.USE_TESTNET = os.getenv('USE_TESTNET', 'true').lower() == 'true'
        
        # Database Configuration
        self.DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///trading_bot.db')
        
        # Logging Configuration
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
        self.LOG_FILE = os.getenv('LOG_FILE', 'logs/trading_bot.log')
        self.MAX_LOG_SIZE = int(os.getenv('MAX_LOG_SIZE', '10485760'))  # 10MB
        self.LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', '5'))
        
        # Trading Configuration
        self.trading = TradingConfig(
            DEFAULT_SYMBOLS=self._parse_symbols(),
            LEVERAGE=float(os.getenv('LEVERAGE', '1.0')),
            RISK_PER_TRADE=float(os.getenv('RISK_PER_TRADE', '0.02')),  # 2%
            MAX_DAILY_TRADES=int(os.getenv('MAX_DAILY_TRADES', '50')),
            MAX_DAILY_LOSS=float(os.getenv('MAX_DAILY_LOSS', '0.05')),  # 5%
            STOP_LOSS_PCT=float(os.getenv('STOP_LOSS_PCT', '0.01')),    # 1%
            TAKE_PROFIT_PCT=float(os.getenv('TAKE_PROFIT_PCT', '0.02')), # 2%
            MIN_TRADE_AMOUNT=float(os.getenv('MIN_TRADE_AMOUNT', '10.0'))
        )
        
        # Strategy Configuration
        self.strategy = StrategyConfig(
            TIMEFRAMES=['1m', '5m', '15m'],
            EMA_FAST=int(os.getenv('EMA_FAST', '9')),
            EMA_SLOW=int(os.getenv('EMA_SLOW', '21')),
            RSI_PERIOD=int(os.getenv('RSI_PERIOD', '14')),
            RSI_OVERBOUGHT=int(os.getenv('RSI_OVERBOUGHT', '70')),
            RSI_OVERSOLD=int(os.getenv('RSI_OVERSOLD', '30')),
            MACD_FAST=int(os.getenv('MACD_FAST', '12')),
            MACD_SLOW=int(os.getenv('MACD_SLOW', '26')),
            MACD_SIGNAL=int(os.getenv('MACD_SIGNAL', '9')),
            BOLLINGER_PERIOD=int(os.getenv('BOLLINGER_PERIOD', '20')),
            BOLLINGER_STD=float(os.getenv('BOLLINGER_STD', '2.0')),
            ATR_PERIOD=int(os.getenv('ATR_PERIOD', '14')),
            VOLUME_THRESHOLD=float(os.getenv('VOLUME_THRESHOLD', '1.5'))
        )
        
        # Backtesting Configuration
        self.BACKTEST_START_DATE = os.getenv('BACKTEST_START_DATE', '2024-01-01')
        self.BACKTEST_END_DATE = os.getenv('BACKTEST_END_DATE', '2024-12-31')
        self.BACKTEST_INITIAL_BALANCE = float(os.getenv('BACKTEST_INITIAL_BALANCE', '10000.0'))
        
        # Performance Configuration
        self.RATE_LIMIT_DELAY = float(os.getenv('RATE_LIMIT_DELAY', '0.1'))
        self.MAX_CONCURRENT_REQUESTS = int(os.getenv('MAX_CONCURRENT_REQUESTS', '10'))
        
    def _parse_authorized_users(self) -> List[int]:
        """Parse authorized user IDs from environment variable"""
        users_str = os.getenv('AUTHORIZED_USERS', '')
        if not users_str:
            return []
        
        try:
            return [int(user_id.strip()) for user_id in users_str.split(',') if user_id.strip()]
        except ValueError:
            return []
    
    def _parse_symbols(self) -> List[str]:
        """Parse trading symbols from environment variable"""
        symbols_str = os.getenv('DEFAULT_SYMBOLS', 
            'BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT,XRPUSDT,DOGEUSDT,ADAUSDT,MATICUSDT,LTCUSDT,DOTUSDT')
        
        return [symbol.strip().upper() for symbol in symbols_str.split(',') if symbol.strip()]
    
    def is_user_authorized(self, user_id: int) -> bool:
        """Check if user is authorized to use the bot"""
        if not self.AUTHORIZED_USERS:
            return True  # If no authorized users specified, allow all
        return user_id in self.AUTHORIZED_USERS
    
    def validate(self) -> bool:
        """Validate configuration"""
        required_fields = [
            'TELEGRAM_TOKEN',
            'BINANCE_API_KEY',
            'BINANCE_SECRET_KEY'
        ]
        
        for field in required_fields:
            if not getattr(self, field):
                return False
        
        return True
    
    def get_binance_config(self) -> dict:
        """Get Binance API configuration"""
        return {
            'api_key': self.BINANCE_API_KEY,
            'api_secret': self.BINANCE_SECRET_KEY,
            'testnet': self.USE_TESTNET
        }
    
    def __repr__(self) -> str:
        """String representation of config (without sensitive data)"""
        return f"Config(testnet={self.USE_TESTNET}, symbols={len(self.trading.DEFAULT_SYMBOLS)})"