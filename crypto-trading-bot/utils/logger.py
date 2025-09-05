"""
Logging Configuration
Advanced logging setup with rotation and formatting
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

class ColoredFormatter(logging.Formatter):
    """Colored formatter for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record):
        # Add color to levelname
        if record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}"
                f"{self.COLORS['RESET']}"
            )
        
        return super().format(record)

class TradingBotFilter(logging.Filter):
    """Custom filter for trading bot logs"""
    
    def filter(self, record):
        # Add timestamp and bot identifier
        record.bot_time = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        return True

def setup_logging(
    log_level: str = "INFO",
    log_file: str = "logs/trading_bot.log",
    max_bytes: int = 10485760,  # 10MB
    backup_count: int = 5,
    console_output: bool = True
) -> None:
    """
    Setup comprehensive logging configuration
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file
        max_bytes: Maximum log file size before rotation
        backup_count: Number of backup files to keep
        console_output: Whether to output to console
    """
    
    # Create logs directory
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # File formatter - detailed for files
    file_formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console formatter - clean for console
    console_formatter = ColoredFormatter(
        fmt='%(bot_time)s | %(levelname)-8s | %(name)-20s | %(message)s'
    )
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setFormatter(file_formatter)
    file_handler.addFilter(TradingBotFilter())
    root_logger.addHandler(file_handler)
    
    # Console handler
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(console_formatter)
        console_handler.addFilter(TradingBotFilter())
        root_logger.addHandler(console_handler)
    
    # Configure third-party loggers
    configure_third_party_loggers()
    
    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info("🔧 Logging system initialized")
    logger.info(f"📁 Log file: {log_file}")
    logger.info(f"📊 Log level: {log_level}")

def configure_third_party_loggers():
    """Configure third-party library loggers"""
    
    # Reduce noise from third-party libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.INFO)
    logging.getLogger('binance').setLevel(logging.INFO)
    logging.getLogger('websocket').setLevel(logging.WARNING)
    logging.getLogger('aiohttp').setLevel(logging.WARNING)

def get_trade_logger() -> logging.Logger:
    """Get specialized logger for trading operations"""
    logger = logging.getLogger('trading')
    return logger

def get_signal_logger() -> logging.Logger:
    """Get specialized logger for signal analysis"""
    logger = logging.getLogger('signals')
    return logger

def get_risk_logger() -> logging.Logger:
    """Get specialized logger for risk management"""
    logger = logging.getLogger('risk')
    return logger

def log_trade_execution(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    order_id: Optional[str] = None
) -> None:
    """Log trade execution details"""
    logger = get_trade_logger()
    message = f"🔄 TRADE | {symbol} | {side.upper()} | Qty: {quantity:.6f} | Price: {price:.6f}"
    if order_id:
        message += f" | Order: {order_id}"
    logger.info(message)

def log_signal_generated(
    symbol: str,
    signal: str,
    confidence: float,
    indicators: dict
) -> None:
    """Log signal generation details"""
    logger = get_signal_logger()
    logger.info(
        f"📊 SIGNAL | {symbol} | {signal.upper()} | "
        f"Confidence: {confidence:.2f} | Indicators: {indicators}"
    )

def log_risk_action(
    symbol: str,
    action: str,
    details: dict
) -> None:
    """Log risk management actions"""
    logger = get_risk_logger()
    logger.warning(f"⚠️ RISK | {symbol} | {action.upper()} | {details}")

def log_performance_metrics(metrics: dict) -> None:
    """Log performance metrics"""
    logger = logging.getLogger('performance')
    logger.info(f"📈 PERFORMANCE | {metrics}")

class PerformanceTimer:
    """Context manager for timing operations"""
    
    def __init__(self, operation_name: str, logger: Optional[logging.Logger] = None):
        self.operation_name = operation_name
        self.logger = logger or logging.getLogger(__name__)
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = (datetime.now() - self.start_time).total_seconds()
            self.logger.debug(f"⏱️ {self.operation_name} took {duration:.3f}s")

# Example usage functions
def test_logging():
    """Test logging configuration"""
    setup_logging()
    
    logger = logging.getLogger(__name__)
    logger.debug("🔍 Debug message")
    logger.info("ℹ️ Info message")
    logger.warning("⚠️ Warning message")
    logger.error("❌ Error message")
    logger.critical("🚨 Critical message")
    
    # Test specialized loggers
    log_trade_execution("BTCUSDT", "buy", 0.001, 45000.0, "12345")
    log_signal_generated("ETHUSDT", "buy", 0.85, {"rsi": 25, "macd": "bullish"})
    log_risk_action("BNBUSDT", "stop_loss", {"price": 300.0, "reason": "max_loss"})

if __name__ == "__main__":
    test_logging()