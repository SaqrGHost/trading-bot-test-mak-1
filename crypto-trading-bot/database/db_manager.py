"""
Database Manager
Handles all database operations and ORM interactions
"""

import logging
from datetime import datetime, timedelta
from datetime import timedelta
import pytz
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager, contextmanager
import json

from sqlalchemy import create_engine, desc, func, and_, or_
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from .models import (
    Base, Trade, Position, Signal, BalanceSnapshot, 
    TradingSession, BacktestResult, OrderStatus, 
    OrderSide, PositionStatus, SignalType
)

class DatabaseManager:
    """Database operations manager"""
    
    def __init__(self, database_url: str = "sqlite:///trading_bot.db"):
        self.database_url = database_url
        self.engine = None
        self.SessionLocal = None
        self.logger = logging.getLogger(__name__)
        
    async def initialize(self):
        """Initialize database connection and create tables"""
        try:
            self.engine = create_engine(
                self.database_url,
                echo=False,  # Set to True for SQL debugging
                pool_pre_ping=True,
                connect_args={"check_same_thread": False} if "sqlite" in self.database_url else {}
            )
            
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            # Create tables
            Base.metadata.create_all(bind=self.engine)
            
            self.logger.info("✅ Database initialized successfully")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize database: {e}")
            raise
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            self.logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    # Trade Operations
    def create_trade(
        self, 
        order_id: str,
        symbol: str,
        side: OrderSide,
        order_type: str,
        quantity: float,
        price: float,
        status: OrderStatus = OrderStatus.NEW,
        position_id: Optional[int] = None
    ) -> Trade:
        """Create a new trade record"""
        try:
            with self.get_session() as session:
                trade = Trade(
                    order_id=order_id,
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    quantity=quantity,
                    price=price,
                    status=status,
                    position_id=position_id
                )
                session.add(trade)
                session.flush()
                
                trade_id = trade.id
                self.logger.info(f"✅ Trade created: {trade_id} - {symbol} {side.value}")
                return trade
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to create trade: {e}")
            raise
    
    def update_trade_status(
        self, 
        order_id: str, 
        status: OrderStatus,
        filled_quantity: Optional[float] = None,
        avg_price: Optional[float] = None,
        commission: Optional[float] = None,
        commission_asset: Optional[str] = None
    ) -> bool:
        """Update trade status and execution details"""
        try:
            with self.get_session() as session:
                trade = session.query(Trade).filter(Trade.order_id == order_id).first()
                
                if not trade:
                    self.logger.warning(f"⚠️ Trade not found: {order_id}")
                    return False
                
                trade.status = status
                trade.updated_at = datetime.now(pytz.UTC)
                
                if filled_quantity is not None:
                    trade.filled_quantity = filled_quantity
                
                if avg_price is not None:
                    trade.avg_price = avg_price
                
                if commission is not None:
                    trade.commission = commission
                    
                if commission_asset is not None:
                    trade.commission_asset = commission_asset
                
                if status == OrderStatus.FILLED:
                    trade.executed_at = datetime.now(pytz.UTC)
                
                self.logger.info(f"✅ Trade updated: {order_id} - {status.value}")
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to update trade: {e}")
            return False
    
    def get_trades(
        self, 
        symbol: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        limit: int = 100
    ) -> List[Trade]:
        """Get trades with optional filtering"""
        try:
            with self.get_session() as session:
                query = session.query(Trade).order_by(desc(Trade.created_at))
                
                if symbol:
                    query = query.filter(Trade.symbol == symbol)
                
                if status:
                    query = query.filter(Trade.status == status)
                
                trades = query.limit(limit).all()
                return trades
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to get trades: {e}")
            return []
    
    # Position Operations
    def create_position(
        self,
        symbol: str,
        side: OrderSide,
        entry_price: float,
        quantity: float,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        strategy_name: Optional[str] = None,
        entry_reason: Optional[str] = None
    ) -> Position:
        """Create a new position"""
        try:
            with self.get_session() as session:
                position = Position(
                    symbol=symbol,
                    side=side,
                    entry_price=entry_price,
                    quantity=quantity,
                    remaining_quantity=quantity,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    strategy_name=strategy_name,
                    entry_reason=entry_reason,
                    status=PositionStatus.OPEN
                )
                session.add(position)
                session.flush()
                
                position_id = position.id
                self.logger.info(f"✅ Position created: {position_id} - {symbol} {side.value}")
                return position
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to create position: {e}")
            raise
    
    def update_position_pnl(
        self,
        position_id: int,
        current_price: float,
        unrealized_pnl: Optional[float] = None
    ) -> bool:
        """Update position P&L"""
        try:
            with self.get_session() as session:
                position = session.query(Position).filter(Position.id == position_id).first()
                
                if not position:
                    return False
                
                if unrealized_pnl is not None:
                    position.unrealized_pnl = unrealized_pnl
                else:
                    # Calculate unrealized P&L
                    if position.side == OrderSide.BUY:
                        position.unrealized_pnl = (current_price - position.entry_price) * position.remaining_quantity
                    else:
                        position.unrealized_pnl = (position.entry_price - current_price) * position.remaining_quantity
                
                # Update max profit/drawdown
                total_pnl = position.unrealized_pnl + position.realized_pnl
                if total_pnl > position.max_profit:
                    position.max_profit = total_pnl
                elif total_pnl < position.max_drawdown:
                    position.max_drawdown = total_pnl
                
                position.updated_at = datetime.now(pytz.UTC)
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to update position P&L: {e}")
            return False
    
    def close_position(
        self,
        position_id: int,
        exit_price: float,
        quantity: float,
        exit_reason: Optional[str] = None
    ) -> bool:
        """Close a position (partially or fully)"""
        try:
            with self.get_session() as session:
                position = session.query(Position).filter(Position.id == position_id).first()
                
                if not position:
                    return False
                
                # Calculate realized P&L for this closing
                if position.side == OrderSide.BUY:
                    pnl = (exit_price - position.entry_price) * quantity
                else:
                    pnl = (position.entry_price - exit_price) * quantity
                
                position.realized_pnl += pnl
                position.remaining_quantity -= quantity
                position.exit_reason = exit_reason
                
                # Check if position is fully closed
                if position.remaining_quantity <= 0:
                    position.status = PositionStatus.CLOSED
                    position.exit_price = exit_price
                    position.closed_at = datetime.now(pytz.UTC)
                    position.unrealized_pnl = 0.0
                
                position.updated_at = datetime.now(pytz.UTC)
                
                self.logger.info(f"✅ Position closed: {position_id} - P&L: {pnl:.2f}")
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to close position: {e}")
            return False
    
    def get_open_positions(self, symbol: Optional[str] = None) -> List[Position]:
        """Get all open positions"""
        try:
            with self.get_session() as session:
                query = session.query(Position).filter(Position.status == PositionStatus.OPEN)
                
                if symbol:
                    query = query.filter(Position.symbol == symbol)
                
                positions = query.order_by(desc(Position.created_at)).all()
                return positions
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to get open positions: {e}")
            return []
    
    # Signal Operations
    def create_signal(
        self,
        symbol: str,
        signal_type: SignalType,
        confidence: float,
        price: float,
        timeframe: str,
        indicators: Dict[str, Any],
        strategy_name: Optional[str] = None,
        signal_details: Optional[Dict] = None
    ) -> Signal:
        """Create a new trading signal"""
        try:
            with self.get_session() as session:
                signal = Signal(
                    symbol=symbol,
                    signal_type=signal_type,
                    confidence=confidence,
                    price=price,
                    timeframe=timeframe,
                    strategy_name=strategy_name,
                    signal_details=json.dumps(signal_details) if signal_details else None,
                    # Technical indicators
                    rsi=indicators.get('rsi'),
                    macd=indicators.get('macd'),
                    macd_signal=indicators.get('macd_signal'),
                    macd_histogram=indicators.get('macd_histogram'),
                    ema_fast=indicators.get('ema_fast'),
                    ema_slow=indicators.get('ema_slow'),
                    bb_upper=indicators.get('bb_upper'),
                    bb_middle=indicators.get('bb_middle'),
                    bb_lower=indicators.get('bb_lower'),
                    atr=indicators.get('atr'),
                    volume=indicators.get('volume'),
                    vwap=indicators.get('vwap')
                )
                session.add(signal)
                session.flush()
                
                signal_id = signal.id
                self.logger.info(f"✅ Signal created: {signal_id} - {symbol} {signal_type.value}")
                return signal
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to create signal: {e}")
            raise
    
    def mark_signal_executed(self, signal_id: int, position_id: Optional[int] = None) -> bool:
        """Mark a signal as executed"""
        try:
            with self.get_session() as session:
                signal = session.query(Signal).filter(Signal.id == signal_id).first()
                
                if not signal:
                    return False
                
                signal.is_executed = True
                signal.executed_at = datetime.now(pytz.UTC)
                
                if position_id:
                    signal.position_id = position_id
                
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to mark signal as executed: {e}")
            return False
    
    def get_recent_signals(
        self, 
        symbol: Optional[str] = None,
        hours: int = 24,
        limit: int = 100
    ) -> List[Signal]:
        """Get recent signals"""
        try:
            with self.get_session() as session:
                cutoff_time = datetime.now(pytz.UTC) - timedelta(hours=hours)
                query = session.query(Signal).filter(
                    Signal.created_at >= cutoff_time
                ).order_by(desc(Signal.created_at))
                
                if symbol:
                    query = query.filter(Signal.symbol == symbol)
                
                signals = query.limit(limit).all()
                return signals
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to get recent signals: {e}")
            return []
    
    # Balance Operations
    def create_balance_snapshot(
        self,
        total_balance: float,
        available_balance: float,
        locked_balance: float = 0.0,
        unrealized_pnl: float = 0.0,
        daily_stats: Optional[Dict] = None,
        performance_metrics: Optional[Dict] = None
    ) -> BalanceSnapshot:
        """Create balance snapshot"""
        try:
            with self.get_session() as session:
                snapshot = BalanceSnapshot(
                    total_balance=total_balance,
                    available_balance=available_balance,
                    locked_balance=locked_balance,
                    unrealized_pnl=unrealized_pnl
                )
                
                if daily_stats:
                    snapshot.daily_pnl = daily_stats.get('daily_pnl', 0.0)
                    snapshot.daily_trades = daily_stats.get('daily_trades', 0)
                    snapshot.daily_volume = daily_stats.get('daily_volume', 0.0)
                    snapshot.daily_commission = daily_stats.get('daily_commission', 0.0)
                
                if performance_metrics:
                    snapshot.total_trades = performance_metrics.get('total_trades', 0)
                    snapshot.winning_trades = performance_metrics.get('winning_trades', 0)
                    snapshot.losing_trades = performance_metrics.get('losing_trades', 0)
                    snapshot.win_rate = performance_metrics.get('win_rate', 0.0)
                    snapshot.profit_factor = performance_metrics.get('profit_factor', 0.0)
                    snapshot.max_drawdown = performance_metrics.get('max_drawdown', 0.0)
                
                session.add(snapshot)
                session.flush()
                
                snapshot_id = snapshot.id
                self.logger.info(f"✅ Balance snapshot created: {snapshot_id}")
                return snapshot
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to create balance snapshot: {e}")
            raise
    
    # Analytics and Reporting
    def get_trading_statistics(
        self, 
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        symbol: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get comprehensive trading statistics"""
        try:
            with self.get_session() as session:
                # Base query for trades
                query = session.query(Trade).filter(Trade.status == OrderStatus.FILLED)
                
                if start_date:
                    query = query.filter(Trade.executed_at >= start_date)
                if end_date:
                    query = query.filter(Trade.executed_at <= end_date)
                if symbol:
                    query = query.filter(Trade.symbol == symbol)
                
                trades = query.all()
                
                # Base query for positions
                pos_query = session.query(Position)
                if start_date:
                    pos_query = pos_query.filter(Position.created_at >= start_date)
                if end_date:
                    pos_query = pos_query.filter(Position.created_at <= end_date)
                if symbol:
                    pos_query = pos_query.filter(Position.symbol == symbol)
                
                positions = pos_query.all()
                
                # Calculate statistics
                stats = self._calculate_statistics(trades, positions)
                
                return stats
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to get trading statistics: {e}")
            return {}
    
    def _calculate_statistics(self, trades: List[Trade], positions: List[Position]) -> Dict[str, Any]:
        """Calculate trading statistics from trades and positions"""
        total_trades = len(trades)
        total_volume = sum(trade.quantity * trade.avg_price for trade in trades if trade.avg_price)
        total_commission = sum(trade.commission for trade in trades)
        
        # Position statistics
        closed_positions = [p for p in positions if p.status == PositionStatus.CLOSED]
        winning_positions = [p for p in closed_positions if p.realized_pnl > 0]
        losing_positions = [p for p in closed_positions if p.realized_pnl < 0]
        
        total_pnl = sum(p.realized_pnl for p in closed_positions)
        total_wins = sum(p.realized_pnl for p in winning_positions)
        total_losses = sum(abs(p.realized_pnl) for p in losing_positions)
        
        win_rate = len(winning_positions) / len(closed_positions) if closed_positions else 0
        profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
        
        avg_win = total_wins / len(winning_positions) if winning_positions else 0
        avg_loss = total_losses / len(losing_positions) if losing_positions else 0
        
        return {
            'total_trades': total_trades,
            'total_volume': total_volume,
            'total_commission': total_commission,
            'total_positions': len(positions),
            'closed_positions': len(closed_positions),
            'winning_positions': len(winning_positions),
            'losing_positions': len(losing_positions),
            'win_rate': win_rate * 100,
            'total_pnl': total_pnl,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'largest_win': max((p.realized_pnl for p in winning_positions), default=0),
            'largest_loss': min((p.realized_pnl for p in losing_positions), default=0),
            'max_drawdown': min((p.max_drawdown for p in positions), default=0)
        }
    
    # Cleanup Operations
    def cleanup_old_data(self, days_to_keep: int = 90) -> bool:
        """Clean up old data to maintain database size"""
        try:
            cutoff_date = datetime.now(pytz.UTC) - timedelta(days=days_to_keep)
            
            with self.get_session() as session:
                # Delete old signals
                old_signals = session.query(Signal).filter(
                    and_(
                        Signal.created_at < cutoff_date,
                        Signal.is_executed == False
                    )
                ).delete()
                
                # Delete old balance snapshots (keep one per day)
                # This is more complex - keep latest snapshot per day
                
                self.logger.info(f"✅ Cleaned up {old_signals} old signals")
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"❌ Failed to cleanup old data: {e}")
            return False