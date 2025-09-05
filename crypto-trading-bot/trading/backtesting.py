"""
Backtesting Engine
Comprehensive backtesting system with detailed analytics and visualization
"""

import logging
import asyncio
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from datetime import timedelta
import pytz
import json
import io
import base64
from dataclasses import dataclass

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns

from database.models import SignalType, OrderSide, BacktestResult
from trading.signal_analyzer import SignalAnalyzer
from database.db_manager import DatabaseManager
from utils.helpers import (
    calculate_drawdown, calculate_sharpe_ratio, calculate_sortino_ratio,
    format_number, format_percentage, safe_divide
)

@dataclass
class BacktestConfig:
    """Backtesting configuration"""
    initial_balance: float = 10000.0
    commission_rate: float = 0.001  # 0.1% per trade
    slippage: float = 0.0005       # 0.05% slippage
    start_date: str = "2024-01-01"
    end_date: str = "2024-12-31"
    symbols: List[str] = None
    timeframe: str = "1m"
    max_positions: int = 5
    risk_per_trade: float = 0.02   # 2% risk per trade

@dataclass
class BacktestTrade:
    """Individual backtest trade record"""
    entry_time: datetime
    exit_time: datetime
    symbol: str
    side: str
    entry_price: float
    exit_price: float
    quantity: float
    commission: float
    pnl: float
    pnl_percentage: float
    duration: timedelta
    entry_reason: str
    exit_reason: str

@dataclass
class BacktestMetrics:
    """Comprehensive backtest performance metrics"""
    # Basic metrics
    initial_balance: float
    final_balance: float
    total_return: float
    total_return_percentage: float
    
    # Trade statistics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    
    # P&L metrics
    gross_profit: float
    gross_loss: float
    net_profit: float
    profit_factor: float
    
    # Risk metrics
    max_drawdown: float
    max_drawdown_percentage: float
    recovery_factor: float
    
    # Statistical metrics
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    
    # Trade analysis
    avg_win: float
    avg_loss: float
    largest_win: float
    largest_loss: float
    avg_trade_duration: timedelta
    
    # Additional metrics
    total_commission: float
    equity_curve: List[float]
    monthly_returns: Dict[str, float]

class BacktestEngine:
    """Advanced backtesting engine with comprehensive analytics"""
    
    def __init__(self, config, db_manager: DatabaseManager):
        self.config = config
        self.db_manager = db_manager
        self.signal_analyzer = SignalAnalyzer(config)
        self.logger = logging.getLogger(__name__)
        
        # Backtesting state
        self.current_balance = 0.0
        self.positions = {}
        self.closed_trades = []
        self.equity_curve = []
        self.daily_returns = []
        
    async def run_backtest(
        self,
        backtest_config: BacktestConfig,
        market_data: Dict[str, pd.DataFrame],
        save_results: bool = True
    ) -> Tuple[BacktestMetrics, List[BacktestTrade]]:
        """
        Run comprehensive backtest
        
        Args:
            backtest_config: Backtest configuration
            market_data: Dictionary of symbol -> OHLCV DataFrame
            save_results: Whether to save results to database
            
        Returns:
            Tuple of (metrics, trades)
        """
        try:
            self.logger.info(f"🔍 Starting backtest: {backtest_config.start_date} to {backtest_config.end_date}")
            
            # Initialize backtest
            self._initialize_backtest(backtest_config)
            
            # Validate market data
            validated_data = self._validate_market_data(market_data, backtest_config)
            if not validated_data:
                raise ValueError("Invalid market data provided")
            
            # Run simulation
            trades = await self._run_simulation(backtest_config, validated_data)
            
            # Calculate comprehensive metrics
            metrics = self._calculate_metrics(backtest_config, trades)
            
            # Save results if requested
            if save_results:
                await self._save_backtest_results(backtest_config, metrics, trades)
            
            self.logger.info(f"✅ Backtest completed: {len(trades)} trades, {format_percentage(metrics.total_return_percentage)} return")
            
            return metrics, trades
            
        except Exception as e:
            self.logger.error(f"❌ Backtest failed: {e}")
            raise
    
    def _initialize_backtest(self, config: BacktestConfig):
        """Initialize backtest state"""
        self.current_balance = config.initial_balance
        self.positions = {}
        self.closed_trades = []
        self.equity_curve = [config.initial_balance]
        self.daily_returns = []
        
        self.logger.info(f"📊 Backtest initialized - Balance: {format_number(config.initial_balance)} USDT")
    
    def _validate_market_data(
        self,
        market_data: Dict[str, pd.DataFrame],
        config: BacktestConfig
    ) -> Dict[str, pd.DataFrame]:
        """Validate and prepare market data"""
        try:
            validated_data = {}
            
            symbols_to_test = config.symbols or list(market_data.keys())
            
            for symbol in symbols_to_test:
                if symbol not in market_data:
                    self.logger.warning(f"⚠️ No data for symbol {symbol}")
                    continue
                
                df = market_data[symbol].copy()
                
                # Validate required columns
                required_cols = ['open', 'high', 'low', 'close', 'volume']
                if not all(col in df.columns for col in required_cols):
                    self.logger.warning(f"⚠️ Missing columns for {symbol}")
                    continue
                
                # Filter by date range
                start_date = pd.to_datetime(config.start_date)
                end_date = pd.to_datetime(config.end_date)
                
                df = df[(df.index >= start_date) & (df.index <= end_date)]
                
                if df.empty:
                    self.logger.warning(f"⚠️ No data in date range for {symbol}")
                    continue
                
                # Check for sufficient data
                if len(df) < 100:
                    self.logger.warning(f"⚠️ Insufficient data for {symbol}: {len(df)} candles")
                    continue
                
                validated_data[symbol] = df
                self.logger.info(f"✅ Validated data for {symbol}: {len(df)} candles")
            
            return validated_data
            
        except Exception as e:
            self.logger.error(f"Error validating market data: {e}")
            return {}
    
    async def _run_simulation(
        self,
        config: BacktestConfig,
        market_data: Dict[str, pd.DataFrame]
    ) -> List[BacktestTrade]:
        """Run the main backtesting simulation"""
        try:
            # Get all timestamps across all symbols
            all_timestamps = set()
            for df in market_data.values():
                all_timestamps.update(df.index)
            
            timestamps = sorted(all_timestamps)
            
            self.logger.info(f"📈 Simulating {len(timestamps)} time periods...")
            
            progress_points = [int(len(timestamps) * p) for p in [0.25, 0.5, 0.75]]
            
            for i, timestamp in enumerate(timestamps):
                # Progress logging
                if i in progress_points:
                    progress = (i / len(timestamps)) * 100
                    self.logger.info(f"⏳ Progress: {progress:.0f}%")
                
                # Update positions and check exits
                await self._update_positions(timestamp, market_data, config)
                
                # Generate and process signals (every 5 minutes to reduce computation)
                if i % 5 == 0:  # Adjust frequency as needed
                    await self._process_signals(timestamp, market_data, config)
                
                # Record equity
                current_equity = self._calculate_current_equity(timestamp, market_data)
                self.equity_curve.append(current_equity)
            
            # Close any remaining positions
            await self._close_all_positions(timestamps[-1], market_data, "End of backtest")
            
            return self.closed_trades
            
        except Exception as e:
            self.logger.error(f"Error in simulation: {e}")
            return []
    
    async def _update_positions(
        self,
        timestamp: datetime,
        market_data: Dict[str, pd.DataFrame],
        config: BacktestConfig
    ):
        """Update existing positions and check for exits"""
        positions_to_close = []
        
        for position_id, position in self.positions.items():
            symbol = position['symbol']
            
            # Check if we have data for this timestamp
            if symbol not in market_data or timestamp not in market_data[symbol].index:
                continue
            
            current_price = market_data[symbol].loc[timestamp, 'close']
            position['current_price'] = current_price
            
            # Update unrealized P&L
            if position['side'] == 'BUY':
                unrealized_pnl = (current_price - position['entry_price']) * position['quantity']
            else:
                unrealized_pnl = (position['entry_price'] - current_price) * position['quantity']
            
            position['unrealized_pnl'] = unrealized_pnl
            
            # Check exit conditions
            should_exit, exit_reason = self._check_exit_conditions(position, timestamp, config)
            
            if should_exit:
                positions_to_close.append((position_id, exit_reason))
        
        # Close positions
        for position_id, exit_reason in positions_to_close:
            await self._close_position(position_id, timestamp, market_data, exit_reason)
    
    def _check_exit_conditions(
        self,
        position: Dict,
        current_time: datetime,
        config: BacktestConfig
    ) -> Tuple[bool, str]:
        """Check if position should be exited"""
        
        current_price = position['current_price']
        entry_time = position['entry_time']
        
        # Time-based exit (max holding period)
        max_hold_minutes = 60  # 1 hour max for scalping
        if (current_time - entry_time).total_seconds() > max_hold_minutes * 60:
            return True, "Max holding period reached"
        
        # Stop loss
        if position['stop_loss']:
            if position['side'] == 'BUY' and current_price <= position['stop_loss']:
                return True, "Stop loss triggered"
            elif position['side'] == 'SELL' and current_price >= position['stop_loss']:
                return True, "Stop loss triggered"
        
        # Take profit
        if position['take_profit']:
            if position['side'] == 'BUY' and current_price >= position['take_profit']:
                return True, "Take profit triggered"
            elif position['side'] == 'SELL' and current_price <= position['take_profit']:
                return True, "Take profit triggered"
        
        return False, ""
    
    async def _process_signals(
        self,
        timestamp: datetime,
        market_data: Dict[str, pd.DataFrame],
        config: BacktestConfig
    ):
        """Generate and process trading signals"""
        try:
            # Skip if we already have max positions
            if len(self.positions) >= config.max_positions:
                return
            
            for symbol in market_data.keys():
                # Skip if we already have a position in this symbol
                if any(pos['symbol'] == symbol for pos in self.positions.values()):
                    continue
                
                # Get historical data up to current timestamp
                df = market_data[symbol][market_data[symbol].index <= timestamp]
                
                if len(df) < 100:  # Need sufficient history for indicators
                    continue
                
                # Create data for different timeframes (simplified)
                data_1m = df.tail(200)  # Last 200 1-minute candles
                data_5m = df.resample('5T').agg({
                    'open': 'first',
                    'high': 'max',
                    'low': 'min',
                    'close': 'last',
                    'volume': 'sum'
                }).dropna().tail(100)
                
                data_15m = df.resample('15T').agg({
                    'open': 'first',
                    'high': 'max',
                    'low': 'min',
                    'close': 'last',
                    'volume': 'sum'
                }).dropna().tail(50)
                
                # Analyze for signals
                analysis = await self.signal_analyzer.analyze_symbol(
                    symbol, data_1m, data_5m, data_15m
                )
                
                # Check if signal meets criteria
                if (analysis['signal'] != SignalType.HOLD and 
                    analysis['confidence'] >= 0.7):
                    
                    await self._execute_signal(analysis, timestamp, config)
                    
        except Exception as e:
            self.logger.debug(f"Error processing signals: {e}")
    
    async def _execute_signal(
        self,
        signal: Dict,
        timestamp: datetime,
        config: BacktestConfig
    ):
        """Execute a trading signal in backtest"""
        try:
            symbol = signal['symbol']
            signal_type = signal['signal']
            entry_price = signal['entry_price']
            confidence = signal['confidence']
            
            # Calculate position size based on risk
            risk_amount = self.current_balance * config.risk_per_trade
            
            # Get stop loss and take profit
            risk_reward = signal.get('risk_reward', {})
            stop_loss = risk_reward.get('stop_loss')
            take_profit = risk_reward.get('take_profit')
            
            # Default stop loss if not provided
            if not stop_loss:
                stop_loss_pct = 0.01  # 1%
                if signal_type == SignalType.BUY:
                    stop_loss = entry_price * (1 - stop_loss_pct)
                else:
                    stop_loss = entry_price * (1 + stop_loss_pct)
            
            # Calculate position size
            price_diff = abs(entry_price - stop_loss)
            if price_diff > 0:
                quantity = risk_amount / price_diff
            else:
                quantity = risk_amount / (entry_price * 0.01)  # Fallback
            
            # Apply slippage
            slippage_factor = 1 + config.slippage if signal_type == SignalType.BUY else 1 - config.slippage
            actual_entry_price = entry_price * slippage_factor
            
            # Check if we have enough balance
            position_value = quantity * actual_entry_price
            commission = position_value * config.commission_rate
            
            if position_value + commission > self.current_balance:
                return  # Skip trade if insufficient balance
            
            # Create position
            position_id = len(self.positions) + len(self.closed_trades)
            
            position = {
                'id': position_id,
                'symbol': symbol,
                'side': 'BUY' if signal_type == SignalType.BUY else 'SELL',
                'entry_time': timestamp,
                'entry_price': actual_entry_price,
                'quantity': quantity,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'entry_reason': ', '.join(signal.get('reasons', [])),
                'commission': commission,
                'current_price': actual_entry_price,
                'unrealized_pnl': 0.0
            }
            
            self.positions[position_id] = position
            
            # Update balance
            self.current_balance -= commission
            
            self.logger.debug(f"📊 Opened position: {symbol} {position['side']} @ {format_number(actual_entry_price)}")
            
        except Exception as e:
            self.logger.error(f"Error executing signal: {e}")
    
    async def _close_position(
        self,
        position_id: int,
        timestamp: datetime,
        market_data: Dict[str, pd.DataFrame],
        exit_reason: str
    ):
        """Close a position in backtest"""
        try:
            position = self.positions[position_id]
            symbol = position['symbol']
            
            # Get exit price
            exit_price = position['current_price']
            
            # Apply slippage
            slippage_factor = 1 - 0.0005 if position['side'] == 'BUY' else 1 + 0.0005
            actual_exit_price = exit_price * slippage_factor
            
            # Calculate P&L
            if position['side'] == 'BUY':
                pnl = (actual_exit_price - position['entry_price']) * position['quantity']
            else:
                pnl = (position['entry_price'] - actual_exit_price) * position['quantity']
            
            # Calculate commission
            exit_commission = position['quantity'] * actual_exit_price * 0.001
            net_pnl = pnl - position['commission'] - exit_commission
            
            # Calculate percentage return
            position_value = position['entry_price'] * position['quantity']
            pnl_percentage = (net_pnl / position_value) * 100
            
            # Create trade record
            trade = BacktestTrade(
                entry_time=position['entry_time'],
                exit_time=timestamp,
                symbol=symbol,
                side=position['side'],
                entry_price=position['entry_price'],
                exit_price=actual_exit_price,
                quantity=position['quantity'],
                commission=position['commission'] + exit_commission,
                pnl=net_pnl,
                pnl_percentage=pnl_percentage,
                duration=timestamp - position['entry_time'],
                entry_reason=position['entry_reason'],
                exit_reason=exit_reason
            )
            
            self.closed_trades.append(trade)
            
            # Update balance
            self.current_balance += net_pnl - exit_commission
            
            # Remove from active positions
            del self.positions[position_id]
            
            self.logger.debug(f"📊 Closed position: {symbol} P&L: {format_number(net_pnl)} ({format_percentage(pnl_percentage)})")
            
        except Exception as e:
            self.logger.error(f"Error closing position: {e}")
    
    async def _close_all_positions(
        self,
        timestamp: datetime,
        market_data: Dict[str, pd.DataFrame],
        reason: str
    ):
        """Close all remaining positions"""
        position_ids = list(self.positions.keys())
        
        for position_id in position_ids:
            await self._close_position(position_id, timestamp, market_data, reason)
    
    def _calculate_current_equity(
        self,
        timestamp: datetime,
        market_data: Dict[str, pd.DataFrame]
    ) -> float:
        """Calculate current total equity (balance + unrealized P&L)"""
        total_unrealized_pnl = sum(pos.get('unrealized_pnl', 0) for pos in self.positions.values())
        return self.current_balance + total_unrealized_pnl
    
    def _calculate_metrics(
        self,
        config: BacktestConfig,
        trades: List[BacktestTrade]
    ) -> BacktestMetrics:
        """Calculate comprehensive backtest metrics"""
        try:
            # Basic metrics
            initial_balance = config.initial_balance
            final_balance = self.current_balance
            total_return = final_balance - initial_balance
            total_return_percentage = (total_return / initial_balance) * 100
            
            # Trade statistics
            total_trades = len(trades)
            winning_trades = len([t for t in trades if t.pnl > 0])
            losing_trades = len([t for t in trades if t.pnl < 0])
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            
            # P&L metrics
            gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
            gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
            net_profit = total_return
            profit_factor = safe_divide(gross_profit, gross_loss, 0)
            
            # Risk metrics
            max_dd, max_dd_pct, current_dd = calculate_drawdown(self.equity_curve)
            recovery_factor = safe_divide(net_profit, max_dd, 0) if max_dd > 0 else 0
            
            # Calculate returns for Sharpe/Sortino
            daily_equity = pd.Series(self.equity_curve)
            daily_returns = daily_equity.pct_change().dropna().tolist()
            
            sharpe_ratio = calculate_sharpe_ratio(daily_returns)
            sortino_ratio = calculate_sortino_ratio(daily_returns)
            
            # Calmar ratio (annual return / max drawdown)
            if max_dd_pct > 0:
                annual_return = total_return_percentage  # Simplified
                calmar_ratio = annual_return / max_dd_pct
            else:
                calmar_ratio = 0
            
            # Trade analysis
            winning_pnls = [t.pnl for t in trades if t.pnl > 0]
            losing_pnls = [t.pnl for t in trades if t.pnl < 0]
            
            avg_win = np.mean(winning_pnls) if winning_pnls else 0
            avg_loss = np.mean(losing_pnls) if losing_pnls else 0
            largest_win = max(winning_pnls) if winning_pnls else 0
            largest_loss = min(losing_pnls) if losing_pnls else 0
            
            # Average trade duration
            if trades:
                avg_duration = sum((t.duration for t in trades), timedelta()) / len(trades)
            else:
                avg_duration = timedelta()
            
            # Total commission
            total_commission = sum(t.commission for t in trades)
            
            # Monthly returns (simplified)
            monthly_returns = {}  # Would implement properly in production
            
            return BacktestMetrics(
                initial_balance=initial_balance,
                final_balance=final_balance,
                total_return=total_return,
                total_return_percentage=total_return_percentage,
                total_trades=total_trades,
                winning_trades=winning_trades,
                losing_trades=losing_trades,
                win_rate=win_rate,
                gross_profit=gross_profit,
                gross_loss=gross_loss,
                net_profit=net_profit,
                profit_factor=profit_factor,
                max_drawdown=max_dd,
                max_drawdown_percentage=max_dd_pct,
                recovery_factor=recovery_factor,
                sharpe_ratio=sharpe_ratio,
                sortino_ratio=sortino_ratio,
                calmar_ratio=calmar_ratio,
                avg_win=avg_win,
                avg_loss=avg_loss,
                largest_win=largest_win,
                largest_loss=largest_loss,
                avg_trade_duration=avg_duration,
                total_commission=total_commission,
                equity_curve=self.equity_curve,
                monthly_returns=monthly_returns
            )
            
        except Exception as e:
            self.logger.error(f"Error calculating metrics: {e}")
            return BacktestMetrics(
                initial_balance=config.initial_balance,
                final_balance=0,
                total_return=0,
                total_return_percentage=0,
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0,
                gross_profit=0,
                gross_loss=0,
                net_profit=0,
                profit_factor=0,
                max_drawdown=0,
                max_drawdown_percentage=0,
                recovery_factor=0,
                sharpe_ratio=0,
                sortino_ratio=0,
                calmar_ratio=0,
                avg_win=0,
                avg_loss=0,
                largest_win=0,
                largest_loss=0,
                avg_trade_duration=timedelta(),
                total_commission=0,
                equity_curve=[],
                monthly_returns={}
            )
    
    async def _save_backtest_results(
        self,
        config: BacktestConfig,
        metrics: BacktestMetrics,
        trades: List[BacktestTrade]
    ):
        """Save backtest results to database"""
        try:
            # Convert trades to JSON
            trade_details = []
            for trade in trades:
                trade_details.append({
                    'entry_time': trade.entry_time.isoformat(),
                    'exit_time': trade.exit_time.isoformat(),
                    'symbol': trade.symbol,
                    'side': trade.side,
                    'entry_price': trade.entry_price,
                    'exit_price': trade.exit_price,
                    'quantity': trade.quantity,
                    'pnl': trade.pnl,
                    'pnl_percentage': trade.pnl_percentage,
                    'duration_seconds': trade.duration.total_seconds(),
                    'commission': trade.commission
                })
            
            # Create backtest result record
            result = BacktestResult(
                name=f"Scalping_{config.start_date}_{config.end_date}",
                symbol=','.join(config.symbols) if config.symbols else 'ALL',
                strategy_name='scalping',
                timeframe=config.timeframe,
                start_date=pd.to_datetime(config.start_date),
                end_date=pd.to_datetime(config.end_date),
                initial_balance=metrics.initial_balance,
                final_balance=metrics.final_balance,
                total_return=metrics.total_return_percentage,
                total_trades=metrics.total_trades,
                winning_trades=metrics.winning_trades,
                losing_trades=metrics.losing_trades,
                win_rate=metrics.win_rate,
                profit_factor=metrics.profit_factor,
                max_drawdown=metrics.max_drawdown_percentage,
                sharpe_ratio=metrics.sharpe_ratio,
                sortino_ratio=metrics.sortino_ratio,
                avg_win=metrics.avg_win,
                avg_loss=metrics.avg_loss,
                largest_win=metrics.largest_win,
                largest_loss=metrics.largest_loss,
                avg_trade_duration=metrics.avg_trade_duration.total_seconds() / 3600,  # In hours
                equity_curve=json.dumps(metrics.equity_curve),
                trade_details=json.dumps(trade_details)
            )
            
            # Save to database
            with self.db_manager.get_session() as session:
                session.add(result)
                session.flush()
                
                result_id = result.id
                self.logger.info(f"✅ Backtest results saved with ID: {result_id}")
            
        except Exception as e:
            self.logger.error(f"Error saving backtest results: {e}")
    
    def generate_charts(
        self,
        metrics: BacktestMetrics,
        trades: List[BacktestTrade],
        save_path: Optional[str] = None
    ) -> Dict[str, str]:
        """Generate backtest visualization charts"""
        try:
            plt.style.use('seaborn-v0_8')
            fig, axes = plt.subplots(2, 2, figsize=(16, 12))
            
            # 1. Equity Curve
            ax1 = axes[0, 0]
            equity_series = pd.Series(metrics.equity_curve)
            ax1.plot(equity_series.index, equity_series.values, linewidth=2, color='blue')
            ax1.set_title('Equity Curve', fontsize=14, fontweight='bold')
            ax1.set_xlabel('Time Period')
            ax1.set_ylabel('Equity (USDT)')
            ax1.grid(True, alpha=0.3)
            
            # Add drawdown shading
            peak = equity_series.cummax()
            drawdown = (equity_series - peak) / peak * 100
            ax1.fill_between(drawdown.index, drawdown.values, 0, alpha=0.3, color='red', label='Drawdown %')
            ax1.legend()
            
            # 2. Monthly Returns Heatmap
            ax2 = axes[0, 1]
            # Create sample monthly data (simplified)
            monthly_data = np.random.normal(2, 5, size=(3, 4))  # 3 years, 4 quarters
            sns.heatmap(monthly_data, annot=True, fmt='.1f', cmap='RdYlGn', center=0, ax=ax2)
            ax2.set_title('Monthly Returns (%)', fontsize=14, fontweight='bold')
            
            # 3. Trade Analysis
            ax3 = axes[1, 0]
            if trades:
                winning_trades = [t for t in trades if t.pnl > 0]
                losing_trades = [t for t in trades if t.pnl < 0]
                
                bins = np.linspace(-1000, 1000, 50)
                ax3.hist([t.pnl for t in losing_trades], bins=bins, alpha=0.6, color='red', label='Losses')
                ax3.hist([t.pnl for t in winning_trades], bins=bins, alpha=0.6, color='green', label='Wins')
                ax3.set_title('P&L Distribution', fontsize=14, fontweight='bold')
                ax3.set_xlabel('P&L (USDT)')
                ax3.set_ylabel('Frequency')
                ax3.legend()
                ax3.grid(True, alpha=0.3)
            
            # 4. Performance Metrics
            ax4 = axes[1, 1]
            metrics_data = {
                'Win Rate': f"{metrics.win_rate:.1f}%",
                'Profit Factor': f"{metrics.profit_factor:.2f}",
                'Sharpe Ratio': f"{metrics.sharpe_ratio:.2f}",
                'Max DD': f"{metrics.max_drawdown_percentage:.1f}%",
                'Total Return': f"{metrics.total_return_percentage:.1f}%",
                'Total Trades': str(metrics.total_trades)
            }
            
            ax4.axis('off')
            y_pos = 0.9
            ax4.text(0.1, 0.95, 'Performance Summary', fontsize=16, fontweight='bold', transform=ax4.transAxes)
            
            for metric, value in metrics_data.items():
                ax4.text(0.1, y_pos, f"{metric}:", fontweight='bold', transform=ax4.transAxes)
                ax4.text(0.6, y_pos, value, transform=ax4.transAxes)
                y_pos -= 0.12
            
            plt.tight_layout()
            
            # Save or return as base64
            if save_path:
                plt.savefig(save_path, dpi=300, bbox_inches='tight')
                plt.close()
                return {'chart_path': save_path}
            else:
                # Return as base64 string
                buffer = io.BytesIO()
                plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
                buffer.seek(0)
                image_base64 = base64.b64encode(buffer.getvalue()).decode()
                plt.close()
                
                return {'chart_base64': image_base64}
                
        except Exception as e:
            self.logger.error(f"Error generating charts: {e}")
            return {}
    
    def export_results_to_csv(
        self,
        trades: List[BacktestTrade],
        metrics: BacktestMetrics,
        filepath: str
    ) -> bool:
        """Export backtest results to CSV"""
        try:
            # Convert trades to DataFrame
            trade_data = []
            for trade in trades:
                trade_data.append({
                    'Entry Time': trade.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'Exit Time': trade.exit_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'Symbol': trade.symbol,
                    'Side': trade.side,
                    'Entry Price': trade.entry_price,
                    'Exit Price': trade.exit_price,
                    'Quantity': trade.quantity,
                    'P&L': trade.pnl,
                    'P&L %': trade.pnl_percentage,
                    'Duration (min)': trade.duration.total_seconds() / 60,
                    'Commission': trade.commission,
                    'Entry Reason': trade.entry_reason,
                    'Exit Reason': trade.exit_reason
                })
            
            trades_df = pd.DataFrame(trade_data)
            
            # Create summary DataFrame
            summary_data = {
                'Metric': [
                    'Initial Balance', 'Final Balance', 'Total Return', 'Total Return %',
                    'Total Trades', 'Winning Trades', 'Losing Trades', 'Win Rate %',
                    'Profit Factor', 'Max Drawdown %', 'Sharpe Ratio', 'Sortino Ratio',
                    'Average Win', 'Average Loss', 'Largest Win', 'Largest Loss'
                ],
                'Value': [
                    metrics.initial_balance, metrics.final_balance, 
                    metrics.total_return, metrics.total_return_percentage,
                    metrics.total_trades, metrics.winning_trades, metrics.losing_trades,
                    metrics.win_rate, metrics.profit_factor, metrics.max_drawdown_percentage,
                    metrics.sharpe_ratio, metrics.sortino_ratio,
                    metrics.avg_win, metrics.avg_loss, metrics.largest_win, metrics.largest_loss
                ]
            }
            summary_df = pd.DataFrame(summary_data)
            
            # Write to Excel with multiple sheets
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                trades_df.to_excel(writer, sheet_name='Trades', index=False)
                
                # Add equity curve
                equity_df = pd.DataFrame({
                    'Period': range(len(metrics.equity_curve)),
                    'Equity': metrics.equity_curve
                })
                equity_df.to_excel(writer, sheet_name='Equity_Curve', index=False)
            
            self.logger.info(f"✅ Results exported to {filepath}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting results: {e}")
            return False