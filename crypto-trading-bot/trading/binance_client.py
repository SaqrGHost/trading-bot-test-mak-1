"""
Binance Client Integration
Handles all Binance API interactions with proper error handling and rate limiting
"""

# SSL Fix for Windows/Development Environment
import ssl
import urllib3
import warnings
import os

# Disable SSL warnings for development/testnet
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings('ignore', message='Unverified HTTPS request')
warnings.filterwarnings('ignore', category=urllib3.exceptions.InsecureRequestWarning)

# Set environment variables to disable SSL verification for testnet
os.environ['PYTHONHTTPSVERIFY'] = '0'
os.environ['SSL_VERIFY'] = 'false'

# Create unverified SSL context
_original_create_default_context = ssl.create_default_context

def _create_unverified_context(*args, **kwargs):
    context = _original_create_default_context(*args, **kwargs)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context

ssl.create_default_context = _create_unverified_context

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timezone
import json
from decimal import Decimal, ROUND_DOWN
import hashlib
import hmac
import time
from urllib.parse import urlencode

import aiohttp
import pandas as pd
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from binance import AsyncClient, BinanceSocketManager

from utils.helpers import retry_on_exception, rate_limit

class BinanceClientWrapper:
    """Enhanced Binance client with advanced features"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.client = None
        self.async_client = None
        self.socket_manager = None
        self.logger = logging.getLogger(__name__)
        
        # Rate limiting
        self.last_request_time = 0
        self.request_weights = {}
        self.order_count_1m = 0
        self.order_count_1s = 0
        
        # Symbol info cache
        self.symbol_info_cache = {}
        self.price_cache = {}
        
        # Connection status
        self.is_connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        
    async def initialize(self):
        """Initialize Binance client connections"""
        try:
            # Initialize synchronous client with SSL bypass
            self.client = Client(
                api_key=self.api_key,
                api_secret=self.api_secret,
                testnet=self.testnet,
                requests_params={
                    'verify': False,
                    'timeout': 30
                }
            )
            
            # Test basic connection first
            try:
                self.client.ping()
                self.logger.info("✅ Binance sync client connected")
            except Exception as e:
                self.logger.error(f"❌ Sync client connection failed: {e}")
                return False
            
            # Initialize asynchronous client with SSL bypass
            try:
                # Create aiohttp connector with SSL disabled
                connector = aiohttp.TCPConnector(
                    ssl=False,
                    verify_ssl=False
                )
                
                self.async_client = await AsyncClient.create(
                    api_key=self.api_key,
                    api_secret=self.api_secret,
                    testnet=self.testnet,
                    requests_params={
                        'verify': False,
                        'timeout': 30
                    }
                )
                
                self.logger.info("✅ Binance async client created")
                
            except Exception as e:
                self.logger.warning(f"⚠️ Async client creation failed, using sync only: {e}")
                # Continue with sync client only
            
            # Test connection with account info
            try:
                account_info = self.client.get_account()
                if account_info:
                    self.is_connected = True
                    self.logger.info(f"✅ Binance client initialized ({'Testnet' if self.testnet else 'Live'})")
                    
                    # Load symbol information
                    await self.load_symbol_info()
                    
                    return True
                else:
                    self.logger.error("❌ Failed to get account info")
                    return False
                    
            except Exception as e:
                self.logger.error(f"❌ Account access test failed: {e}")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Binance client: {e}")
            return False
    
    async def close(self):
        """Close all connections"""
        try:
            if self.socket_manager:
                await self.socket_manager.close()
            
            if self.async_client:
                await self.async_client.close_connection()
                
            self.is_connected = False
            self.logger.info("👋 Binance client connections closed")
            
        except Exception as e:
            self.logger.error(f"Error closing connections: {e}")
    
    @retry_on_exception(max_attempts=3, delay=1.0)
    async def get_account_info(self) -> Optional[Dict]:
        """Get account information"""
        try:
            if self.async_client:
                account = await self.async_client.get_account()
            else:
                account = self.client.get_account()
            return account
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error getting account info: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error getting account info: {e}")
            return None
    
    @retry_on_exception(max_attempts=3, delay=1.0)
    async def get_balance(self, asset: str = "USDT") -> float:
        """Get balance for specific asset"""
        try:
            if self.async_client:
                account = await self.get_account_info()
            else:
                account = self.client.get_account()
                
            if not account:
                return 0.0
            
            for balance in account['balances']:
                if balance['asset'] == asset:
                    return float(balance['free'])
            
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error getting balance for {asset}: {e}")
            return 0.0
    
    async def load_symbol_info(self):
        """Load and cache symbol information"""
        try:
            if self.async_client:
                exchange_info = await self.async_client.get_exchange_info()
            else:
                exchange_info = self.client.get_exchange_info()
            
            for symbol_data in exchange_info['symbols']:
                symbol = symbol_data['symbol']
                
                # Extract important filters
                price_filter = next((f for f in symbol_data['filters'] if f['filterType'] == 'PRICE_FILTER'), {})
                lot_size_filter = next((f for f in symbol_data['filters'] if f['filterType'] == 'LOT_SIZE'), {})
                min_notional_filter = next((f for f in symbol_data['filters'] if f['filterType'] == 'MIN_NOTIONAL'), {})
                
                self.symbol_info_cache[symbol] = {
                    'baseAsset': symbol_data['baseAsset'],
                    'quoteAsset': symbol_data['quoteAsset'],
                    'status': symbol_data['status'],
                    'baseAssetPrecision': symbol_data['baseAssetPrecision'],
                    'quotePrecision': symbol_data['quotePrecision'],
                    'minPrice': float(price_filter.get('minPrice', 0)),
                    'maxPrice': float(price_filter.get('maxPrice', 0)),
                    'tickSize': float(price_filter.get('tickSize', 0)),
                    'minQty': float(lot_size_filter.get('minQty', 0)),
                    'maxQty': float(lot_size_filter.get('maxQty', 0)),
                    'stepSize': float(lot_size_filter.get('stepSize', 0)),
                    'minNotional': float(min_notional_filter.get('minNotional', 0))
                }
            
            self.logger.info(f"✅ Loaded info for {len(self.symbol_info_cache)} symbols")
            
        except Exception as e:
            self.logger.error(f"Error loading symbol info: {e}")
    
    def format_quantity(self, symbol: str, quantity: float) -> str:
        """Format quantity according to symbol's LOT_SIZE filter"""
        if symbol not in self.symbol_info_cache:
            return f"{quantity:.8f}"
        
        step_size = self.symbol_info_cache[symbol]['stepSize']
        if step_size == 0:
            return f"{quantity:.8f}"
        
        # Round down to step size
        precision = len(str(step_size).split('.')[-1]) if '.' in str(step_size) else 0
        quantity_decimal = Decimal(str(quantity))
        step_decimal = Decimal(str(step_size))
        
        rounded_qty = (quantity_decimal // step_decimal) * step_decimal
        return f"{rounded_qty:.{precision}f}"
    
    def format_price(self, symbol: str, price: float) -> str:
        """Format price according to symbol's PRICE_FILTER"""
        if symbol not in self.symbol_info_cache:
            return f"{price:.8f}"
        
        tick_size = self.symbol_info_cache[symbol]['tickSize']
        if tick_size == 0:
            return f"{price:.8f}"
        
        # Round to tick size
        precision = len(str(tick_size).split('.')[-1]) if '.' in str(tick_size) else 0
        price_decimal = Decimal(str(price))
        tick_decimal = Decimal(str(tick_size))
        
        rounded_price = round(price_decimal / tick_decimal) * tick_decimal
        return f"{rounded_price:.{precision}f}"
    
    def validate_order(self, symbol: str, quantity: float, price: float) -> Tuple[bool, str]:
        """Validate order parameters against symbol filters"""
        if symbol not in self.symbol_info_cache:
            return False, f"Symbol {symbol} not found in cache"
        
        info = self.symbol_info_cache[symbol]
        
        # Check quantity
        if quantity < info['minQty']:
            return False, f"Quantity {quantity} below minimum {info['minQty']}"
        
        if info['maxQty'] > 0 and quantity > info['maxQty']:
            return False, f"Quantity {quantity} above maximum {info['maxQty']}"
        
        # Check price
        if price < info['minPrice']:
            return False, f"Price {price} below minimum {info['minPrice']}"
        
        if info['maxPrice'] > 0 and price > info['maxPrice']:
            return False, f"Price {price} above maximum {info['maxPrice']}"
        
        # Check notional value
        notional = quantity * price
        if notional < info['minNotional']:
            return False, f"Notional {notional} below minimum {info['minNotional']}"
        
        return True, "Valid"
    
    @retry_on_exception(max_attempts=3, delay=1.0)
    async def get_ticker_price(self, symbol: str) -> Optional[float]:
        """Get current ticker price"""
        try:
            if self.async_client:
                ticker = await self.async_client.get_symbol_ticker(symbol=symbol)
            else:
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                
            price = float(ticker['price'])
            self.price_cache[symbol] = price
            return price
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error getting ticker for {symbol}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error getting ticker for {symbol}: {e}")
            return None
    
    @retry_on_exception(max_attempts=3, delay=1.0)
    async def get_klines(
        self, 
        symbol: str, 
        interval: str, 
        limit: int = 100,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> Optional[List[List]]:
        """Get kline/candlestick data"""
        try:
            if self.async_client:
                klines = await self.async_client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit,
                    startTime=start_time,
                    endTime=end_time
                )
            else:
                klines = self.client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit,
                    startTime=start_time,
                    endTime=end_time
                )
            return klines
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error getting klines for {symbol}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error getting klines for {symbol}: {e}")
            return None
    
    async def get_historical_data(
        self, 
        symbol: str, 
        interval: str, 
        start_date: datetime,
        end_date: datetime
    ) -> Optional[pd.DataFrame]:
        """Get historical OHLCV data as pandas DataFrame"""
        try:
            start_ts = int(start_date.timestamp() * 1000)
            end_ts = int(end_date.timestamp() * 1000)
            
            all_klines = []
            current_start = start_ts
            
            while current_start < end_ts:
                klines = await self.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=1000,
                    start_time=current_start,
                    end_time=end_ts
                )
                
                if not klines:
                    break
                
                all_klines.extend(klines)
                
                # Update start time for next batch
                current_start = klines[-1][0] + 1
                
                # Rate limiting
                await asyncio.sleep(0.1)
            
            if not all_klines:
                return None
            
            # Convert to DataFrame
            df = pd.DataFrame(all_klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_volume',
                'taker_buy_quote_volume', 'ignore'
            ])
            
            # Convert types
            numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'quote_volume']
            df[numeric_columns] = df[numeric_columns].astype(float)
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error getting historical data for {symbol}: {e}")
            return None
    
    @retry_on_exception(max_attempts=2, delay=0.5)
    async def place_market_order(
        self, 
        symbol: str, 
        side: str, 
        quantity: float,
        test_order: bool = False
    ) -> Optional[Dict]:
        """Place a market order"""
        try:
            # Format quantity
            formatted_qty = self.format_quantity(symbol, quantity)
            
            # Validate minimum quantity
            is_valid, message = self.validate_order(symbol, float(formatted_qty), 0)
            if not is_valid:
                self.logger.error(f"Invalid order parameters: {message}")
                return None
            
            if test_order or self.testnet:
                # Test order or testnet
                if self.async_client:
                    order = await self.async_client.create_test_order(
                        symbol=symbol,
                        side=side.upper(),
                        type='MARKET',
                        quantity=formatted_qty
                    )
                else:
                    order = self.client.create_test_order(
                        symbol=symbol,
                        side=side.upper(),
                        type='MARKET',
                        quantity=formatted_qty
                    )
                
                # Create mock response for test orders
                order = {
                    'symbol': symbol,
                    'orderId': f"TEST_{int(time.time())}",
                    'clientOrderId': f"TEST_{int(time.time())}",
                    'transactTime': int(time.time() * 1000),
                    'price': '0.00000000',
                    'origQty': formatted_qty,
                    'executedQty': formatted_qty,
                    'status': 'FILLED',
                    'timeInForce': 'GTC',
                    'type': 'MARKET',
                    'side': side.upper()
                }
            else:
                # Real order
                if self.async_client:
                    order = await self.async_client.order_market(
                        symbol=symbol,
                        side=side.upper(),
                        quantity=formatted_qty
                    )
                else:
                    order = self.client.order_market(
                        symbol=symbol,
                        side=side.upper(),
                        quantity=formatted_qty
                    )
            
            self.logger.info(f"✅ Market order placed: {symbol} {side} {formatted_qty}")
            return order
            
        except BinanceOrderException as e:
            self.logger.error(f"Binance order error: {e}")
            return None
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error placing order: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error placing market order: {e}")
            return None
    
    @retry_on_exception(max_attempts=2, delay=0.5)
    async def place_limit_order(
        self, 
        symbol: str, 
        side: str, 
        quantity: float, 
        price: float,
        time_in_force: str = 'GTC',
        test_order: bool = False
    ) -> Optional[Dict]:
        """Place a limit order"""
        try:
            # Format parameters
            formatted_qty = self.format_quantity(symbol, quantity)
            formatted_price = self.format_price(symbol, price)
            
            # Validate order
            is_valid, message = self.validate_order(symbol, float(formatted_qty), float(formatted_price))
            if not is_valid:
                self.logger.error(f"Invalid order parameters: {message}")
                return None
            
            if test_order or self.testnet:
                # Test order
                if self.async_client:
                    order = await self.async_client.create_test_order(
                        symbol=symbol,
                        side=side.upper(),
                        type='LIMIT',
                        timeInForce=time_in_force,
                        quantity=formatted_qty,
                        price=formatted_price
                    )
                else:
                    order = self.client.create_test_order(
                        symbol=symbol,
                        side=side.upper(),
                        type='LIMIT',
                        timeInForce=time_in_force,
                        quantity=formatted_qty,
                        price=formatted_price
                    )
                
                # Create mock response
                order = {
                    'symbol': symbol,
                    'orderId': f"TEST_{int(time.time())}",
                    'clientOrderId': f"TEST_{int(time.time())}",
                    'transactTime': int(time.time() * 1000),
                    'price': formatted_price,
                    'origQty': formatted_qty,
                    'executedQty': '0.00000000',
                    'status': 'NEW',
                    'timeInForce': time_in_force,
                    'type': 'LIMIT',
                    'side': side.upper()
                }
            else:
                # Real order
                if self.async_client:
                    order = await self.async_client.order_limit(
                        symbol=symbol,
                        side=side.upper(),
                        quantity=formatted_qty,
                        price=formatted_price,
                        timeInForce=time_in_force
                    )
                else:
                    order = self.client.order_limit(
                        symbol=symbol,
                        side=side.upper(),
                        quantity=formatted_qty,
                        price=formatted_price,
                        timeInForce=time_in_force
                    )
            
            self.logger.info(f"✅ Limit order placed: {symbol} {side} {formatted_qty} @ {formatted_price}")
            return order
            
        except BinanceOrderException as e:
            self.logger.error(f"Binance order error: {e}")
            return None
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error placing limit order: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error placing limit order: {e}")
            return None
    
    @retry_on_exception(max_attempts=2, delay=0.5)
    async def place_stop_loss_order(
        self, 
        symbol: str, 
        side: str, 
        quantity: float, 
        stop_price: float,
        test_order: bool = False
    ) -> Optional[Dict]:
        """Place a stop loss market order"""
        try:
            formatted_qty = self.format_quantity(symbol, quantity)
            formatted_stop_price = self.format_price(symbol, stop_price)
            
            if test_order or self.testnet:
                # Create mock response
                order = {
                    'symbol': symbol,
                    'orderId': f"TEST_SL_{int(time.time())}",
                    'clientOrderId': f"TEST_SL_{int(time.time())}",
                    'transactTime': int(time.time() * 1000),
                    'price': '0.00000000',
                    'origQty': formatted_qty,
                    'executedQty': '0.00000000',
                    'status': 'NEW',
                    'timeInForce': 'GTC',
                    'type': 'STOP_LOSS_MARKET',
                    'side': side.upper(),
                    'stopPrice': formatted_stop_price
                }
            else:
                # Real order
                if self.async_client:
                    order = await self.async_client.create_order(
                        symbol=symbol,
                        side=side.upper(),
                        type='STOP_LOSS_MARKET',
                        quantity=formatted_qty,
                        stopPrice=formatted_stop_price
                    )
                else:
                    order = self.client.create_order(
                        symbol=symbol,
                        side=side.upper(),
                        type='STOP_LOSS_MARKET',
                        quantity=formatted_qty,
                        stopPrice=formatted_stop_price
                    )
            
            self.logger.info(f"✅ Stop loss order placed: {symbol} {side} {formatted_qty} @ {formatted_stop_price}")
            return order
            
        except Exception as e:
            self.logger.error(f"Error placing stop loss order: {e}")
            return None
    
    @retry_on_exception(max_attempts=3, delay=0.5)
    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        """Cancel an order"""
        try:
            if self.testnet:
                self.logger.info(f"✅ Test order cancelled: {symbol} {order_id}")
                return True
            
            if self.async_client:
                result = await self.async_client.cancel_order(
                    symbol=symbol,
                    orderId=order_id
                )
            else:
                result = self.client.cancel_order(
                    symbol=symbol,
                    orderId=order_id
                )
            
            self.logger.info(f"✅ Order cancelled: {symbol} {order_id}")
            return True
            
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error cancelling order: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Error cancelling order: {e}")
            return False
    
    @retry_on_exception(max_attempts=3, delay=0.5)
    async def get_order_status(self, symbol: str, order_id: str) -> Optional[Dict]:
        """Get order status"""
        try:
            if self.testnet and order_id.startswith('TEST'):
                # Mock response for test orders
                return {
                    'symbol': symbol,
                    'orderId': order_id,
                    'status': 'FILLED',
                    'executedQty': '1.0',
                    'cummulativeQuoteQty': '100.0'
                }
            
            if self.async_client:
                order = await self.async_client.get_order(
                    symbol=symbol,
                    orderId=order_id
                )
            else:
                order = self.client.get_order(
                    symbol=symbol,
                    orderId=order_id
                )
            
            return order
            
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error getting order status: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error getting order status: {e}")
            return None
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Get all open orders"""
        try:
            if self.async_client:
                if symbol:
                    orders = await self.async_client.get_open_orders(symbol=symbol)
                else:
                    orders = await self.async_client.get_open_orders()
            else:
                if symbol:
                    orders = self.client.get_open_orders(symbol=symbol)
                else:
                    orders = self.client.get_open_orders()
            
            return orders
            
        except BinanceAPIException as e:
            self.logger.error(f"Binance API error getting open orders: {e}")
            return []
        except Exception as e:
            self.logger.error(f"Error getting open orders: {e}")
            return []
    
    def calculate_position_size(
        self, 
        balance: float, 
        risk_percentage: float, 
        entry_price: float, 
        stop_loss_price: float
    ) -> float:
        """Calculate position size based on risk management"""
        if stop_loss_price <= 0 or entry_price <= 0:
            return 0.0
        
        risk_amount = balance * (risk_percentage / 100)
        price_difference = abs(entry_price - stop_loss_price)
        
        if price_difference == 0:
            return 0.0
        
        position_size = risk_amount / price_difference
        return position_size
    
    async def start_websocket_streams(self, symbols: List[str], callback):
        """Start WebSocket streams for real-time data"""
        try:
            if not self.async_client:
                await self.initialize()
            
            self.socket_manager = BinanceSocketManager(self.async_client)
            
            # Start ticker streams
            streams = [f"{symbol.lower()}@ticker" for symbol in symbols]
            
            # Start multiplex socket
            multiplex_socket = self.socket_manager.multiplex_socket(streams)
            
            async with multiplex_socket as stream:
                while True:
                    try:
                        data = await stream.recv()
                        await callback(data)
                    except Exception as e:
                        self.logger.error(f"WebSocket stream error: {e}")
                        break
                        
        except Exception as e:
            self.logger.error(f"Error starting WebSocket streams: {e}")
            
    async def health_check(self) -> bool:
        """Check if the connection is healthy"""
        try:
            if self.async_client:
                server_time = await self.async_client.get_server_time()
            else:
                server_time = self.client.get_server_time()
            return bool(server_time)
        except:
            return False