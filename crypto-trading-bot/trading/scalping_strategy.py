"""
Advanced Scalping Strategy
Multi-timeframe scalping strategy with sophisticated signal filtering
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
from datetime import datetime, timedelta
from datetime import timedelta
import pytz
import numpy as np

from database.models import SignalType, OrderSide, PositionStatus
from trading.signal_analyzer import SignalAnalyzer
from trading.binance_client import BinanceClientWrapper
from database.db_manager import DatabaseManager
from utils.helpers import format_number, format_percentage, Timer

class ScalpingStrategy:
    """Advanced scalping strategy with multi-timeframe analysis"""
    
    def __init__(self, config, binance_client: BinanceClientWrapper, db_manager: DatabaseManager):
        self.config = config
        self.binance_client = binance_client
        self.db_manager = db_manager
        self.signal_analyzer = SignalAnalyzer(config)
        self.logger = logging.getLogger(__name__)
        
        # Strategy parameters
        self.symbols = config.trading.DEFAULT_SYMBOLS
        self.timeframes = config.strategy.TIMEFRAMES
        self.min_confidence = 0.7  # Minimum signal confidence
        self.max_positions = 5     # Maximum concurrent positions
        self.position_hold_time = 300  # Maximum position hold time in seconds (5 minutes)
        
        # Data storage
        self.market_data = {}
        self.active_positions = {}
        self.signal_history = {}
        self.performance_metrics = {
            'total_signals': 0,
            'executed_signals': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl': 0.0
        }
        
        # Strategy state
        self.is_running = False
        self.last_update = {}
        
    async def initialize(self) -> bool:
        """Initialize strategy components"""
        try:
            self.logger.info("🔧 Initializing scalping strategy...")
            
            # Initialize data structures
            for symbol in self.symbols:
                self.market_data[symbol] = {}
                self.signal_history[symbol] = []
                self.last_update[symbol] = datetime.now(pytz.UTC)
                
                for timeframe in self.timeframes:
                    self.market_data[symbol][timeframe] = pd.DataFrame()
            
            # Load initial market data
            await self.load_initial_data()
            
            # Load active positions from database
            await self.load_active_positions()
            
            self.logger.info("✅ Scalping strategy initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize scalping strategy: {e}")
            return False
    
    async def load_initial_data(self):
        """Load initial market data for all symbols and timeframes"""
        self.logger.info("📊 Loading initial market data...")
        
        tasks = []
        for symbol in self.symbols:
            for timeframe in self.timeframes:
                task = asyncio.create_task(
                    self._load_symbol_data(symbol, timeframe, limit=200)
                )
                tasks.append(task)
        
        # Execute all data loading tasks concurrently
        await asyncio.gather(*tasks, return_exceptions=True)
        
        self.logger.info(f"✅ Loaded initial data for {len(self.symbols)} symbols")
    
    async def _load_symbol_data(self, symbol: str, timeframe: str, limit: int = 100):
        """Load historical data for a specific symbol and timeframe"""
        try:
            klines = await self.binance_client.get_klines(symbol, timeframe, limit)
            
            if klines:
                df = pd.DataFrame(klines, columns=[
                    'timestamp', 'open', 'high', 'low', 'close', 'volume',
                    'close_time', 'quote_volume', 'trades', 'taker_buy_volume',
                    'taker_buy_quote_volume', 'ignore'
                ])
                
                # Convert types
                numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'quote_volume']
                df[numeric_columns] = df[numeric_columns].astype(float)
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df.set_index('timestamp', inplace=True)
                
                self.market_data[symbol][timeframe] = df
                
        except Exception as e:
            self.logger.error(f"Error loading data for {symbol} {timeframe}: {e}")
    
    async def load_active_positions(self):
        """Load active positions from database"""
        try:
            open_positions = self.db_manager.get_open_positions()
            
            for position in open_positions:
                self.active_positions[position.id] = {
                    'position': position,
                    'entry_time': position.created_at,
                    'last_update': datetime.now(pytz.UTC),
                    'unrealized_pnl': position.unrealized_pnl
                }
            
            self.logger.info(f"📈 Loaded {len(open_positions)} active positions")
            
        except Exception as e:
            self.logger.error(f"Error loading active positions: {e}")
    
    async def start(self):
        """Start the scalping strategy"""
        if self.is_running:
            self.logger.warning("⚠️ Strategy is already running")
            return
        
        self.is_running = True
        self.logger.info("🚀 Starting scalping strategy...")
        
        try:
            # Main strategy loop
            while self.is_running:
                await self._strategy_cycle()
                await asyncio.sleep(1)  # Run every second for scalping
                
        except asyncio.CancelledError:
            self.logger.info("🛑 Strategy cancelled")
        except Exception as e:
            self.logger.error(f"❌ Strategy error: {e}")
        finally:
            self.is_running = False
            self.logger.info("👋 Scalping strategy stopped")
    
    async def stop(self):
        """Stop the scalping strategy"""
        self.is_running = False
        self.logger.info("🛑 Stopping scalping strategy...")
    
    async def _strategy_cycle(self):
        """Main strategy cycle - runs every second"""
        try:
            current_time = datetime.now(pytz.UTC)
            
            # Update market data for all symbols
            await self._update_market_data()
            
            # Update active positions P&L
            await self._update_positions_pnl()
            
            # Check for position exits
            await self._check_position_exits()
            
            # Generate and analyze signals (every 5 seconds to reduce load)
            if current_time.second % 5 == 0:
                await self._analyze_all_symbols()
            
            # Execute signals (if any)
            await self._execute_signals()
            
            # Risk management checks
            await self._risk_management_checks()
            
        except Exception as e:
            self.logger.error(f"Error in strategy cycle: {e}")
    
    async def _update_market_data(self):
        """Update market data with latest prices"""
        try:
            # Get current prices for all symbols
            price_tasks = []
            for symbol in self.symbols:
                task = asyncio.create_task(self.binance_client.get_ticker_price(symbol))
                price_tasks.append((symbol, task))
            
            # Update last known prices
            for symbol, task in price_tasks:
                try:
                    price = await task
                    if price:
                        # Update the latest close price in 1m data
                        if (symbol in self.market_data and 
                            '1m' in self.market_data[symbol] and 
                            not self.market_data[symbol]['1m'].empty):
                            
                            # For scalping, we simulate updating the current candle
                            # In a real implementation, you'd use WebSocket for real-time updates
                            current_time = datetime.now(pytz.UTC)
                            
                            # If it's time for a new candle (new minute)
                            last_candle_time = self.market_data[symbol]['1m'].index[-1]
                            if current_time.minute != last_candle_time.minute:
                                # Add new candle data
                                await self._add_new_candle(symbol, price, current_time)
                            else:
                                # Update current candle close price
                                self.market_data[symbol]['1m'].iloc[-1, self.market_data[symbol]['1m'].columns.get_loc('close')] = price
                            
                except Exception as e:
                    self.logger.debug(f"Error updating price for {symbol}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error updating market data: {e}")
    
    async def _add_new_candle(self, symbol: str, current_price: float, current_time: datetime):
        """Add new candle data (simplified for demo)"""
        try:
            # This is a simplified implementation
            # In production, you'd get actual OHLCV data from WebSocket
            
            # Create new candle with current price
            new_row = pd.Series({
                'open': current_price,
                'high': current_price,
                'low': current_price,
                'close': current_price,
                'volume': 1000.0,  # Placeholder
                'quote_volume': current_price * 1000.0
            }, name=current_time.replace(second=0, microsecond=0))
            
            # Add to dataframe
            self.market_data[symbol]['1m'] = pd.concat([
                self.market_data[symbol]['1m'],
                new_row.to_frame().T
            ])
            
            # Keep only last 200 candles
            self.market_data[symbol]['1m'] = self.market_data[symbol]['1m'].tail(200)
            
        except Exception as e:
            self.logger.debug(f"Error adding new candle for {symbol}: {e}")
    
    async def _update_positions_pnl(self):
        """Update P&L for all active positions"""
        try:
            for position_id, position_data in self.active_positions.items():
                position = position_data['position']
                
                # Get current price
                current_price = await self.binance_client.get_ticker_price(position.symbol)
                
                if current_price:
                    # Update position P&L in database
                    self.db_manager.update_position_pnl(position_id, current_price)
                    
                    # Update local data
                    if position.side == OrderSide.BUY:
                        unrealized_pnl = (current_price - position.entry_price) * position.remaining_quantity
                    else:
                        unrealized_pnl = (position.entry_price - current_price) * position.remaining_quantity
                    
                    position_data['unrealized_pnl'] = unrealized_pnl
                    position_data['last_update'] = datetime.now(pytz.UTC)
                    
        except Exception as e:
            self.logger.debug(f"Error updating positions P&L: {e}")
    
    async def _check_position_exits(self):
        """Check if any positions should be exited"""
        try:
            positions_to_close = []
            
            for position_id, position_data in self.active_positions.items():
                position = position_data['position']
                current_time = datetime.now(pytz.UTC)
                entry_time = position_data['entry_time']
                
                # Get current price
                current_price = await self.binance_client.get_ticker_price(position.symbol)
                if not current_price:
                    continue
                
                should_close = False
                exit_reason = ""
                
                # Time-based exit (scalping - quick exits)
                time_elapsed = (current_time - entry_time).total_seconds()
                if time_elapsed > self.position_hold_time:
                    should_close = True
                    exit_reason = "Time limit reached"
                
                # Stop loss check
                elif position.stop_loss:
                    if (position.side == OrderSide.BUY and current_price <= position.stop_loss) or \
                       (position.side == OrderSide.SELL and current_price >= position.stop_loss):
                        should_close = True
                        exit_reason = "Stop loss triggered"
                
                # Take profit check
                elif position.take_profit:
                    if (position.side == OrderSide.BUY and current_price >= position.take_profit) or \
                       (position.side == OrderSide.SELL and current_price <= position.take_profit):
                        should_close = True
                        exit_reason = "Take profit triggered"
                
                if should_close:
                    positions_to_close.append((position_id, position, exit_reason))
            
            # Execute position closes
            for position_id, position, exit_reason in positions_to_close:
                await self._close_position(position_id, position, exit_reason)
                
        except Exception as e:
            self.logger.error(f"Error checking position exits: {e}")
    
    async def _close_position(self, position_id: int, position, exit_reason: str):
        """Close a position"""
        try:
            # Determine order side (opposite of position side)
            order_side = 'SELL' if position.side == OrderSide.BUY else 'BUY'
            
            # Place market order to close position
            order = await self.binance_client.place_market_order(
                symbol=position.symbol,
                side=order_side,
                quantity=position.remaining_quantity
            )
            
            if order:
                # Get current price for P&L calculation
                current_price = await self.binance_client.get_ticker_price(position.symbol)
                
                if current_price:
                    # Close position in database
                    success = self.db_manager.close_position(
                        position_id=position_id,
                        exit_price=current_price,
                        quantity=position.remaining_quantity,
                        exit_reason=exit_reason
                    )
                    
                    if success:
                        # Calculate P&L
                        if position.side == OrderSide.BUY:
                            pnl = (current_price - position.entry_price) * position.remaining_quantity
                        else:
                            pnl = (position.entry_price - current_price) * position.remaining_quantity
                        
                        # Update performance metrics
                        if pnl > 0:
                            self.performance_metrics['winning_trades'] += 1
                        else:
                            self.performance_metrics['losing_trades'] += 1
                        
                        self.performance_metrics['total_pnl'] += pnl
                        
                        # Remove from active positions
                        if position_id in self.active_positions:
                            del self.active_positions[position_id]
                        
                        self.logger.info(
                            f"✅ Position closed: {position.symbol} "
                            f"{position.side.value} P&L: {format_number(pnl)} "
                            f"Reason: {exit_reason}"
                        )
                        
                        # Create trade record
                        self.db_manager.create_trade(
                            order_id=order.get('orderId', 'CLOSE_' + str(position_id)),
                            symbol=position.symbol,
                            side=OrderSide.SELL if position.side == OrderSide.BUY else OrderSide.BUY,
                            order_type='MARKET',
                            quantity=position.remaining_quantity,
                            price=current_price,
                            position_id=position_id
                        )
                        
        except Exception as e:
            self.logger.error(f"Error closing position {position_id}: {e}")
    
    async def _analyze_all_symbols(self):
        """Analyze all symbols for trading signals"""
        try:
            with Timer("Signal analysis"):
                analysis_tasks = []
                
                for symbol in self.symbols:
                    if (symbol in self.market_data and 
                        all(tf in self.market_data[symbol] for tf in self.timeframes) and
                        all(not self.market_data[symbol][tf].empty for tf in self.timeframes)):
                        
                        task = asyncio.create_task(self._analyze_symbol(symbol))
                        analysis_tasks.append(task)
                
                # Run all analyses concurrently
                results = await asyncio.gather(*analysis_tasks, return_exceptions=True)
                
                # Process results
                for result in results:
                    if isinstance(result, dict) and result.get('signal') != SignalType.HOLD:
                        await self._process_signal(result)
                        
        except Exception as e:
            self.logger.error(f"Error analyzing symbols: {e}")
    
    async def _analyze_symbol(self, symbol: str) -> Dict[str, Any]:
        """Analyze single symbol for signals"""
        try:
            # Get market data for all timeframes
            data_1m = self.market_data[symbol]['1m']
            data_5m = self.market_data[symbol].get('5m', pd.DataFrame())
            data_15m = self.market_data[symbol].get('15m', pd.DataFrame())
            
            # If we don't have 5m or 15m data, resample from 1m
            if data_5m.empty and len(data_1m) >= 5:
                data_5m = self._resample_data(data_1m, '5T')
            
            if data_15m.empty and len(data_1m) >= 15:
                data_15m = self._resample_data(data_1m, '15T')
            
            # Run signal analysis
            analysis = await self.signal_analyzer.analyze_symbol(
                symbol, data_1m, data_5m, data_15m
            )
            
            # Update signal history
            self.signal_history[symbol].append(analysis)
            
            # Keep only last 100 signals
            self.signal_history[symbol] = self.signal_history[symbol][-100:]
            
            # Update performance metrics
            self.performance_metrics['total_signals'] += 1
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
            return {'symbol': symbol, 'signal': SignalType.HOLD, 'confidence': 0.0}
    
    def _resample_data(self, data: pd.DataFrame, frequency: str) -> pd.DataFrame:
        """Resample 1-minute data to higher timeframes"""
        try:
            if data.empty:
                return pd.DataFrame()
            
            resampled = data.resample(frequency).agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum',
                'quote_volume': 'sum'
            }).dropna()
            
            return resampled
            
        except Exception as e:
            self.logger.error(f"Error resampling data: {e}")
            return pd.DataFrame()
    
    async def _process_signal(self, signal: Dict[str, Any]):
        """Process a trading signal"""
        try:
            symbol = signal['symbol']
            signal_type = signal['signal']
            confidence = signal['confidence']
            
            # Check if signal meets minimum confidence threshold
            if confidence < self.min_confidence:
                return
            
            # Check if we already have a position in this symbol
            for position_data in self.active_positions.values():
                if position_data['position'].symbol == symbol:
                    return  # Skip if already in position
            
            # Check maximum positions limit
            if len(self.active_positions) >= self.max_positions:
                return
            
            # Store signal for potential execution
            signal['timestamp'] = datetime.now(pytz.UTC)
            
            # Add to execution queue (simplified - in production use proper queue)
            await self._queue_signal_for_execution(signal)
            
        except Exception as e:
            self.logger.error(f"Error processing signal: {e}")
    
    async def _queue_signal_for_execution(self, signal: Dict[str, Any]):
        """Queue signal for execution"""
        try:
            # Store in database
            indicators = signal.get('indicators', {})
            
            # Extract latest indicator values safely
            rsi = None
            macd = None
            macd_signal = None
            macd_histogram = None
            ema_fast = None
            ema_slow = None
            
            if indicators:
                rsi_arr = indicators.get('rsi')
                if rsi_arr is not None and len(rsi_arr) > 0:
                    rsi = float(rsi_arr[-1]) if not np.isnan(rsi_arr[-1]) else None
                
                macd_arr = indicators.get('macd')
                if macd_arr is not None and len(macd_arr) > 0:
                    macd = float(macd_arr[-1]) if not np.isnan(macd_arr[-1]) else None
                
                macd_signal_arr = indicators.get('macd_signal')
                if macd_signal_arr is not None and len(macd_signal_arr) > 0:
                    macd_signal = float(macd_signal_arr[-1]) if not np.isnan(macd_signal_arr[-1]) else None
                
                macd_hist_arr = indicators.get('macd_histogram')
                if macd_hist_arr is not None and len(macd_hist_arr) > 0:
                    macd_histogram = float(macd_hist_arr[-1]) if not np.isnan(macd_hist_arr[-1]) else None
                
                ema_9_arr = indicators.get('ema_9')
                if ema_9_arr is not None and len(ema_9_arr) > 0:
                    ema_fast = float(ema_9_arr[-1]) if not np.isnan(ema_9_arr[-1]) else None
                
                ema_21_arr = indicators.get('ema_21')
                if ema_21_arr is not None and len(ema_21_arr) > 0:
                    ema_slow = float(ema_21_arr[-1]) if not np.isnan(ema_21_arr[-1]) else None
            
            signal_record = self.db_manager.create_signal(
                symbol=signal['symbol'],
                signal_type=signal['signal'],
                confidence=signal['confidence'],
                price=signal['entry_price'],
                timeframe=signal.get('timeframe', '1m'),
                indicators={
                    'rsi': rsi,
                    'macd': macd,
                    'macd_signal': macd_signal,
                    'macd_histogram': macd_histogram,
                    'ema_fast': ema_fast,
                    'ema_slow': ema_slow
                },
                strategy_name='scalping',
                signal_details=signal.get('reasons', [])
            )
            
            # Add to execution queue
            signal['signal_id'] = signal_record.id
            
            # For demo purposes, execute immediately
            # In production, you might want a proper execution queue
            await self._execute_signal(signal)
            
        except Exception as e:
            self.logger.error(f"Error queuing signal: {e}")
    
    async def _execute_signals(self):
        """Execute queued signals (placeholder for now)"""
        # This method is called from the main loop but actual execution
        # happens in _queue_signal_for_execution for this demo
        pass
    
    async def _execute_signal(self, signal: Dict[str, Any]):
        """Execute a trading signal"""
        try:
            symbol = signal['symbol']
            signal_type = signal['signal']
            confidence = signal['confidence']
            entry_price = signal['entry_price']
            
            # Calculate position size based on risk management
            account_balance = await self.binance_client.get_balance("USDT")
            
            if account_balance < self.config.trading.MIN_TRADE_AMOUNT:
                self.logger.warning(f"Insufficient balance: {account_balance} USDT")
                return
            
            # Risk-based position sizing
            risk_amount = account_balance * self.config.trading.RISK_PER_TRADE
            
            # Get stop loss and take profit from signal
            risk_reward = signal.get('risk_reward', {})
            stop_loss = risk_reward.get('stop_loss')
            take_profit = risk_reward.get('take_profit')
            
            if not stop_loss:
                # Default stop loss at 1%
                if signal_type == SignalType.BUY:
                    stop_loss = entry_price * (1 - self.config.trading.STOP_LOSS_PCT)
                else:
                    stop_loss = entry_price * (1 + self.config.trading.STOP_LOSS_PCT)
            
            if not take_profit:
                # Default take profit at 2%
                if signal_type == SignalType.BUY:
                    take_profit = entry_price * (1 + self.config.trading.TAKE_PROFIT_PCT)
                else:
                    take_profit = entry_price * (1 - self.config.trading.TAKE_PROFIT_PCT)
            
            # Calculate position size
            price_diff = abs(entry_price - stop_loss)
            if price_diff > 0:
                position_size = risk_amount / price_diff
                # Ensure minimum trade amount
                if position_size * entry_price < self.config.trading.MIN_TRADE_AMOUNT:
                    position_size = self.config.trading.MIN_TRADE_AMOUNT / entry_price
            else:
                position_size = self.config.trading.MIN_TRADE_AMOUNT / entry_price
            
            # Place market order
            order_side = 'BUY' if signal_type == SignalType.BUY else 'SELL'
            
            order = await self.binance_client.place_market_order(
                symbol=symbol,
                side=order_side,
                quantity=position_size
            )
            
            if order:
                # Create position record
                position_side = OrderSide.BUY if signal_type == SignalType.BUY else OrderSide.SELL
                
                position = self.db_manager.create_position(
                    symbol=symbol,
                    side=position_side,
                    entry_price=entry_price,
                    quantity=position_size,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    strategy_name='scalping',
                    entry_reason=', '.join(signal.get('reasons', []))
                )
                
                # Add to active positions
                self.active_positions[position.id] = {
                    'position': position,
                    'entry_time': datetime.now(pytz.UTC),
                    'last_update': datetime.now(pytz.UTC),
                    'unrealized_pnl': 0.0
                }
                
                # Mark signal as executed
                if 'signal_id' in signal:
                    self.db_manager.mark_signal_executed(signal['signal_id'], position.id)
                
                # Update performance metrics
                self.performance_metrics['executed_signals'] += 1
                
                self.logger.info(
                    f"✅ Position opened: {symbol} {order_side} "
                    f"Qty: {format_number(position_size)} "
                    f"Price: {format_number(entry_price)} "
                    f"Confidence: {format_percentage(confidence * 100)}"
                )
                
                # Create trade record
                self.db_manager.create_trade(
                    order_id=order.get('orderId', 'OPEN_' + str(position.id)),
                    symbol=symbol,
                    side=position_side,
                    order_type='MARKET',
                    quantity=position_size,
                    price=entry_price,
                    position_id=position.id
                )
                
        except Exception as e:
            self.logger.error(f"Error executing signal for {signal.get('symbol', 'unknown')}: {e}")
    
    async def _risk_management_checks(self):
        """Perform risk management checks"""
        try:
            current_time = datetime.now(pytz.UTC)
            
            # Daily loss limit check
            if current_time.hour == 0 and current_time.minute == 0:
                # Reset daily metrics (simplified)
                pass
            
            # Check total P&L
            total_unrealized_pnl = sum(
                pos_data['unrealized_pnl'] for pos_data in self.active_positions.values()
            )
            
            # If total unrealized loss exceeds daily limit, close all positions
            if total_unrealized_pnl < -(await self.binance_client.get_balance("USDT") * self.config.trading.MAX_DAILY_LOSS):
                self.logger.warning("⚠️ Daily loss limit reached - closing all positions")
                await self._close_all_positions("Daily loss limit reached")
            
        except Exception as e:
            self.logger.error(f"Error in risk management checks: {e}")
    
    async def _close_all_positions(self, reason: str):
        """Close all active positions"""
        try:
            positions_to_close = list(self.active_positions.items())
            
            for position_id, position_data in positions_to_close:
                await self._close_position(position_id, position_data['position'], reason)
                
        except Exception as e:
            self.logger.error(f"Error closing all positions: {e}")
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get strategy performance summary"""
        try:
            total_trades = self.performance_metrics['winning_trades'] + self.performance_metrics['losing_trades']
            win_rate = (self.performance_metrics['winning_trades'] / total_trades * 100) if total_trades > 0 else 0
            
            return {
                'active_positions': len(self.active_positions),
                'total_signals': self.performance_metrics['total_signals'],
                'executed_signals': self.performance_metrics['executed_signals'],
                'execution_rate': (self.performance_metrics['executed_signals'] / self.performance_metrics['total_signals'] * 100) if self.performance_metrics['total_signals'] > 0 else 0,
                'total_trades': total_trades,
                'winning_trades': self.performance_metrics['winning_trades'],
                'losing_trades': self.performance_metrics['losing_trades'],
                'win_rate': win_rate,
                'total_pnl': self.performance_metrics['total_pnl'],
                'is_running': self.is_running
            }
            
        except Exception as e:
            self.logger.error(f"Error getting performance summary: {e}")
            return {}
    
    def get_recent_signals(self, symbol: Optional[str] = None, limit: int = 10) -> List[Dict]:
        """Get recent signals for a symbol or all symbols"""
        try:
            if symbol and symbol in self.signal_history:
                return self.signal_history[symbol][-limit:]
            else:
                # Get recent signals from all symbols
                all_signals = []
                for sym_signals in self.signal_history.values():
                    all_signals.extend(sym_signals)
                
                # Sort by timestamp and return most recent
                all_signals.sort(key=lambda x: x.get('timestamp', datetime.min), reverse=True)
                return all_signals[:limit]
                
        except Exception as e:
            self.logger.error(f"Error getting recent signals: {e}")
            return []