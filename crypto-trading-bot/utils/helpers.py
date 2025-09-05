"""
Utility Helper Functions
Common utility functions used across the trading bot
"""

import asyncio
import functools
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Union
import json
import hashlib
import hmac
from decimal import Decimal, ROUND_DOWN
import numpy as np
import pandas as pd

# Fix timezone imports - use pytz instead of datetime.timezone
from datetime import datetime, timedelta
import pytz

def retry_on_exception(max_attempts: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)):
    """Decorator to retry function on exception"""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts - 1:
                        raise
                    
                    logger = logging.getLogger(func.__module__)
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}. Retrying in {delay}s...")
                    await asyncio.sleep(delay * (2 ** attempt))  # Exponential backoff
            
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts - 1:
                        raise
                    
                    logger = logging.getLogger(func.__module__)
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}. Retrying in {delay}s...")
                    time.sleep(delay * (2 ** attempt))
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

def rate_limit(calls_per_second: float = 10.0):
    """Decorator to rate limit function calls"""
    min_interval = 1.0 / calls_per_second
    last_called = [0.0]
    
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed
            if left_to_wait > 0:
                await asyncio.sleep(left_to_wait)
            ret = await func(*args, **kwargs)
            last_called[0] = time.time()
            return ret
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed
            if left_to_wait > 0:
                time.sleep(left_to_wait)
            ret = func(*args, **kwargs)
            last_called[0] = time.time()
            return ret
            
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

def format_number(value: Union[int, float], decimals: int = 2) -> str:
    """Format number with appropriate decimal places"""
    if value == 0:
        return "0.00"
    
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.{decimals}f}M"
    elif abs(value) >= 1_000:
        return f"{value / 1_000:.{decimals}f}K"
    else:
        return f"{value:.{decimals}f}"

def format_percentage(value: float, decimals: int = 2) -> str:
    """Format percentage with sign and color indicator"""
    sign = "+" if value >= 0 else ""
    emoji = "🟢" if value >= 0 else "🔴"
    return f"{emoji} {sign}{value:.{decimals}f}%"

def format_currency(value: float, currency: str = "USDT", decimals: int = 2) -> str:
    """Format currency value"""
    return f"{format_number(value, decimals)} {currency}"

def format_datetime(dt: datetime, include_seconds: bool = True) -> str:
    """Format datetime for display using pytz"""
    utc = pytz.UTC
    
    # Ensure datetime is timezone-aware
    if dt.tzinfo is None:
        dt = utc.localize(dt)
    elif dt.tzinfo != utc:
        dt = dt.astimezone(utc)
    
    # Convert to local time (you can change this to any timezone you prefer)
    # For now, keep in UTC
    if include_seconds:
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    else:
        return dt.strftime("%Y-%m-%d %H:%M UTC")

def get_utc_now() -> datetime:
    """Get current UTC datetime using pytz"""
    return datetime.now(pytz.UTC)

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two values"""
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / old_value) * 100

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safe division that returns default value if denominator is zero"""
    if denominator == 0 or denominator is None or np.isnan(denominator):
        return default
    return numerator / denominator

def round_to_precision(value: float, precision: int) -> float:
    """Round value to specified decimal precision"""
    if precision < 0:
        precision = 0
    return round(value, precision)

def round_down_to_precision(value: float, precision: int) -> float:
    """Round down value to specified decimal precision"""
    multiplier = 10 ** precision
    return int(value * multiplier) / multiplier

def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def parse_timeframe_to_seconds(timeframe: str) -> int:
    """Convert timeframe string to seconds"""
    timeframe_map = {
        '1m': 60,
        '3m': 180,
        '5m': 300,
        '15m': 900,
        '30m': 1800,
        '1h': 3600,
        '2h': 7200,
        '4h': 14400,
        '6h': 21600,
        '8h': 28800,
        '12h': 43200,
        '1d': 86400,
        '3d': 259200,
        '1w': 604800,
        '1M': 2592000
    }
    return timeframe_map.get(timeframe, 60)

def parse_timeframe_to_minutes(timeframe: str) -> int:
    """Convert timeframe string to minutes"""
    return parse_timeframe_to_seconds(timeframe) // 60

def get_timeframe_start(dt: datetime, timeframe: str) -> datetime:
    """Get the start of the timeframe period for given datetime"""
    if timeframe == '1m':
        return dt.replace(second=0, microsecond=0)
    elif timeframe == '5m':
        minute = (dt.minute // 5) * 5
        return dt.replace(minute=minute, second=0, microsecond=0)
    elif timeframe == '15m':
        minute = (dt.minute // 15) * 15
        return dt.replace(minute=minute, second=0, microsecond=0)
    elif timeframe == '1h':
        return dt.replace(minute=0, second=0, microsecond=0)
    elif timeframe == '1d':
        return dt.replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        return dt

def calculate_atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> List[float]:
    """Calculate Average True Range (ATR)"""
    if len(highs) < period + 1:
        return [0.0] * len(highs)
    
    true_ranges = []
    
    for i in range(1, len(highs)):
        tr1 = highs[i] - lows[i]
        tr2 = abs(highs[i] - closes[i-1])
        tr3 = abs(lows[i] - closes[i-1])
        
        true_range = max(tr1, tr2, tr3)
        true_ranges.append(true_range)
    
    # Calculate ATR using simple moving average
    atr_values = []
    
    for i in range(len(true_ranges)):
        if i < period - 1:
            atr_values.append(0.0)
        else:
            atr = sum(true_ranges[i-period+1:i+1]) / period
            atr_values.append(atr)
    
    # Prepend zero for the first value (no previous close)
    return [0.0] + atr_values

def calculate_vwap(prices: List[float], volumes: List[float]) -> List[float]:
    """Calculate Volume Weighted Average Price (VWAP)"""
    if len(prices) != len(volumes):
        return [0.0] * len(prices)
    
    vwap_values = []
    cumulative_price_volume = 0
    cumulative_volume = 0
    
    for price, volume in zip(prices, volumes):
        cumulative_price_volume += price * volume
        cumulative_volume += volume
        
        if cumulative_volume > 0:
            vwap = cumulative_price_volume / cumulative_volume
        else:
            vwap = price
            
        vwap_values.append(vwap)
    
    return vwap_values

def validate_symbol(symbol: str) -> bool:
    """Validate if symbol format is correct"""
    if not symbol or len(symbol) < 6:
        return False
    
    # Check if it ends with USDT, BUSD, BTC, ETH
    valid_quote_assets = ['USDT', 'BUSD', 'BTC', 'ETH', 'BNB']
    
    for quote in valid_quote_assets:
        if symbol.endswith(quote):
            base = symbol[:-len(quote)]
            if len(base) >= 2 and base.isalpha():
                return True
    
    return False

def parse_symbol(symbol: str) -> tuple:
    """Parse symbol into base and quote assets"""
    valid_quote_assets = ['USDT', 'BUSD', 'BTC', 'ETH', 'BNB']
    
    for quote in sorted(valid_quote_assets, key=len, reverse=True):
        if symbol.endswith(quote):
            base = symbol[:-len(quote)]
            return base, quote
    
    return symbol, ''

def generate_order_id() -> str:
    """Generate unique order ID"""
    timestamp = int(time.time() * 1000)
    return f"BOT_{timestamp}"

def hash_string(text: str) -> str:
    """Generate hash of string"""
    return hashlib.sha256(text.encode()).hexdigest()[:16]

def create_signature(query_string: str, secret: str) -> str:
    """Create HMAC signature for API requests"""
    return hmac.new(
        secret.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for file operations"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename[:255]  # Limit length

def parse_json_safely(json_string: str, default: Any = None) -> Any:
    """Parse JSON string safely"""
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError):
        return default

def serialize_to_json(data: Any, indent: Optional[int] = None) -> str:
    """Serialize data to JSON string"""
    try:
        return json.dumps(data, indent=indent, default=str)
    except (TypeError, ValueError) as e:
        logging.error(f"Error serializing to JSON: {e}")
        return "{}"

def calculate_drawdown(equity_curve: List[float]) -> tuple:
    """Calculate maximum drawdown from equity curve"""
    if not equity_curve:
        return 0.0, 0.0, 0.0
    
    peak = equity_curve[0]
    max_dd = 0.0
    max_dd_percent = 0.0
    current_dd = 0.0
    
    for value in equity_curve:
        if value > peak:
            peak = value
            current_dd = 0.0
        else:
            current_dd = peak - value
            if current_dd > max_dd:
                max_dd = current_dd
                max_dd_percent = (current_dd / peak) * 100 if peak > 0 else 0.0
    
    return max_dd, max_dd_percent, current_dd

def calculate_sharpe_ratio(returns: List[float], risk_free_rate: float = 0.0) -> float:
    """Calculate Sharpe ratio"""
    if not returns or len(returns) < 2:
        return 0.0
    
    returns_array = np.array(returns)
    excess_returns = returns_array - risk_free_rate
    
    if np.std(excess_returns) == 0:
        return 0.0
    
    return np.mean(excess_returns) / np.std(excess_returns)

def calculate_sortino_ratio(returns: List[float], risk_free_rate: float = 0.0) -> float:
    """Calculate Sortino ratio (uses downside deviation)"""
    if not returns or len(returns) < 2:
        return 0.0
    
    returns_array = np.array(returns)
    excess_returns = returns_array - risk_free_rate
    
    # Calculate downside deviation
    negative_returns = excess_returns[excess_returns < 0]
    
    if len(negative_returns) == 0:
        return float('inf')
    
    downside_deviation = np.std(negative_returns)
    
    if downside_deviation == 0:
        return 0.0
    
    return np.mean(excess_returns) / downside_deviation

def get_emoji_for_pnl(pnl: float) -> str:
    """Get appropriate emoji for P&L value"""
    if pnl > 0:
        return "🟢" if pnl > 10 else "🔵"
    elif pnl < 0:
        return "🔴" if pnl < -10 else "🟡"
    else:
        return "⚪"

def get_trend_emoji(value: float, threshold: float = 0.1) -> str:
    """Get trend emoji based on value"""
    if value > threshold:
        return "📈"
    elif value < -threshold:
        return "📉"
    else:
        return "➡️"

def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """Split list into chunks of specified size"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

def merge_dicts(*dicts: Dict) -> Dict:
    """Merge multiple dictionaries"""
    result = {}
    for d in dicts:
        if d:
            result.update(d)
    return result

def flatten_dict(d: Dict, parent_key: str = '', sep: str = '_') -> Dict:
    """Flatten nested dictionary"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)

def get_utc_timestamp() -> int:
    """Get current UTC timestamp in milliseconds"""
    return int(get_utc_now().timestamp() * 1000)

def timestamp_to_datetime(timestamp: Union[int, float]) -> datetime:
    """Convert timestamp to datetime object"""
    # Handle both seconds and milliseconds
    if timestamp > 1e10:  # Likely milliseconds
        timestamp = timestamp / 1000
    
    return datetime.fromtimestamp(timestamp, pytz.UTC)

def datetime_to_timestamp(dt: datetime) -> int:
    """Convert datetime to timestamp in milliseconds"""
    return int(dt.timestamp() * 1000)

class Timer:
    """Simple timer context manager"""
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
        self.logger = logging.getLogger(__name__)
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, *args):
        if self.start_time:
            duration = time.time() - self.start_time
            self.logger.debug(f"⏱️ {self.name} took {duration:.3f}s")

def validate_config_value(value: Any, value_type: type, min_value: Any = None, max_value: Any = None) -> bool:
    """Validate configuration value"""
    try:
        # Type check
        if not isinstance(value, value_type):
            converted_value = value_type(value)
        else:
            converted_value = value
        
        # Range check
        if min_value is not None and converted_value < min_value:
            return False
        
        if max_value is not None and converted_value > max_value:
            return False
        
        return True
        
    except (ValueError, TypeError):
        return False

# Example usage functions for testing
def test_helpers():
    """Test helper functions"""
    logger = logging.getLogger(__name__)
    
    # Test formatting
    logger.info(f"Format number: {format_number(1234567.89)}")
    logger.info(f"Format percentage: {format_percentage(5.67)}")
    logger.info(f"Format currency: {format_currency(1000.50)}")
    
    # Test calculations
    sample_data = [100, 105, 102, 110, 95, 120]
    logger.info(f"Drawdown: {calculate_drawdown(sample_data)}")
    
    # Test timer
    with Timer("Test operation"):
        time.sleep(0.1)

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    test_helpers()