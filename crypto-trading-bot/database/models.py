"""
Database Models
SQLAlchemy models for trading data
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from decimal import Decimal

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, 
    Text, ForeignKey, Enum as SQLEnum, Index, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()

class OrderStatus(Enum):
    """Order status enumeration"""
    NEW = "NEW"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

class OrderType(Enum):
    """Order type enumeration"""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LOSS = "STOP_LOSS"
    STOP_LOSS_LIMIT = "STOP_LOSS_LIMIT"
    TAKE_PROFIT = "TAKE_PROFIT"
    TAKE_PROFIT_LIMIT = "TAKE_PROFIT_LIMIT"

class OrderSide(Enum):
    """Order side enumeration"""
    BUY = "BUY"
    SELL = "SELL"

class PositionStatus(Enum):
    """Position status enumeration"""
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    STOPPED = "STOPPED"

class SignalType(Enum):
    """Signal type enumeration"""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

class Trade(Base):
    """Trade execution model"""
    __tablename__ = 'trades'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(100), unique=True, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(SQLEnum(OrderSide), nullable=False)
    order_type = Column(SQLEnum(OrderType), nullable=False)
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    filled_quantity = Column(Float, default=0.0)
    avg_price = Column(Float, nullable=True)
    status = Column(SQLEnum(OrderStatus), nullable=False, default=OrderStatus.NEW)
    commission = Column(Float, default=0.0)
    commission_asset = Column(String(10), nullable=True)
    created_at = Column(DateTime(timezone=True), default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    executed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    position_id = Column(Integer, ForeignKey('positions.id'), nullable=True)
    position = relationship("Position", back_populates="trades")
    
    # Indexes
    __table_args__ = (
        Index('idx_trades_symbol_created', 'symbol', 'created_at'),
        Index('idx_trades_status_created', 'status', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Trade(id={self.id}, symbol={self.symbol}, side={self.side}, status={self.status})>"

class Position(Base):
    """Trading position model"""
    __tablename__ = 'positions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(SQLEnum(OrderSide), nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=True)
    quantity = Column(Float, nullable=False)
    remaining_quantity = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)
    status = Column(SQLEnum(PositionStatus), nullable=False, default=PositionStatus.OPEN)
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)
    commission_total = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Strategy information
    strategy_name = Column(String(50), nullable=True)
    entry_reason = Column(Text, nullable=True)
    exit_reason = Column(Text, nullable=True)
    
    # Risk management
    max_drawdown = Column(Float, default=0.0)
    max_profit = Column(Float, default=0.0)
    
    # Relationships
    trades = relationship("Trade", back_populates="position")
    signals = relationship("Signal", back_populates="position")
    
    # Indexes
    __table_args__ = (
        Index('idx_positions_symbol_status', 'symbol', 'status'),
        Index('idx_positions_created_status', 'created_at', 'status'),
    )
    
    @property
    def total_pnl(self) -> float:
        """Calculate total P&L"""
        return self.realized_pnl + self.unrealized_pnl
    
    @property
    def roi_percentage(self) -> float:
        """Calculate ROI percentage"""
        if self.entry_price == 0:
            return 0.0
        entry_value = self.entry_price * self.quantity
        return (self.total_pnl / entry_value) * 100
    
    def __repr__(self):
        return f"<Position(id={self.id}, symbol={self.symbol}, side={self.side}, status={self.status})>"

class Signal(Base):
    """Trading signal model"""
    __tablename__ = 'signals'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)
    signal_type = Column(SQLEnum(SignalType), nullable=False)
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    price = Column(Float, nullable=False)
    timeframe = Column(String(10), nullable=False)
    
    # Technical indicators
    rsi = Column(Float, nullable=True)
    macd = Column(Float, nullable=True)
    macd_signal = Column(Float, nullable=True)
    macd_histogram = Column(Float, nullable=True)
    ema_fast = Column(Float, nullable=True)
    ema_slow = Column(Float, nullable=True)
    bb_upper = Column(Float, nullable=True)
    bb_middle = Column(Float, nullable=True)
    bb_lower = Column(Float, nullable=True)
    atr = Column(Float, nullable=True)
    volume = Column(Float, nullable=True)
    vwap = Column(Float, nullable=True)
    
    # Signal details
    strategy_name = Column(String(50), nullable=True)
    signal_details = Column(Text, nullable=True)  # JSON string
    is_executed = Column(Boolean, default=False)
    executed_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=func.now(), index=True)
    
    # Relationships
    position_id = Column(Integer, ForeignKey('positions.id'), nullable=True)
    position = relationship("Position", back_populates="signals")
    
    # Indexes
    __table_args__ = (
        Index('idx_signals_symbol_type', 'symbol', 'signal_type'),
        Index('idx_signals_created_executed', 'created_at', 'is_executed'),
        Index('idx_signals_confidence_created', 'confidence', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Signal(id={self.id}, symbol={self.symbol}, type={self.signal_type}, confidence={self.confidence})>"

class BalanceSnapshot(Base):
    """Account balance snapshot model"""
    __tablename__ = 'balance_snapshots'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    total_balance = Column(Float, nullable=False)
    available_balance = Column(Float, nullable=False)
    locked_balance = Column(Float, default=0.0)
    unrealized_pnl = Column(Float, default=0.0)
    
    # Daily statistics
    daily_pnl = Column(Float, default=0.0)
    daily_trades = Column(Integer, default=0)
    daily_volume = Column(Float, default=0.0)
    daily_commission = Column(Float, default=0.0)
    
    # Performance metrics
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    profit_factor = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), default=func.now(), index=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_balance_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<BalanceSnapshot(id={self.id}, balance={self.total_balance}, created_at={self.created_at})>"

class TradingSession(Base):
    """Trading session model"""
    __tablename__ = 'trading_sessions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_name = Column(String(100), nullable=False)
    strategy_name = Column(String(50), nullable=False)
    symbols = Column(Text, nullable=False)  # JSON array of symbols
    
    # Session parameters
    initial_balance = Column(Float, nullable=False)
    risk_per_trade = Column(Float, nullable=False)
    max_daily_trades = Column(Integer, nullable=False)
    max_daily_loss = Column(Float, nullable=False)
    
    # Session status
    is_active = Column(Boolean, default=False)
    is_testnet = Column(Boolean, default=True)
    
    # Session statistics
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    total_pnl = Column(Float, default=0.0)
    total_commission = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    stopped_at = Column(DateTime(timezone=True), nullable=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_sessions_active_created', 'is_active', 'created_at'),
    )
    
    def __repr__(self):
        return f"<TradingSession(id={self.id}, name={self.session_name}, active={self.is_active})>"

class BacktestResult(Base):
    """Backtest result model"""
    __tablename__ = 'backtest_results'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    symbol = Column(String(20), nullable=False)
    strategy_name = Column(String(50), nullable=False)
    timeframe = Column(String(10), nullable=False)
    
    # Test parameters
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    initial_balance = Column(Float, nullable=False)
    
    # Results
    final_balance = Column(Float, nullable=False)
    total_return = Column(Float, nullable=False)
    total_trades = Column(Integer, nullable=False)
    winning_trades = Column(Integer, nullable=False)
    losing_trades = Column(Integer, nullable=False)
    win_rate = Column(Float, nullable=False)
    profit_factor = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    sharpe_ratio = Column(Float, nullable=True)
    sortino_ratio = Column(Float, nullable=True)
    
    # Additional metrics
    avg_win = Column(Float, nullable=True)
    avg_loss = Column(Float, nullable=True)
    largest_win = Column(Float, nullable=True)
    largest_loss = Column(Float, nullable=True)
    avg_trade_duration = Column(Float, nullable=True)  # In hours
    
    # Detailed results (JSON)
    equity_curve = Column(Text, nullable=True)  # JSON array
    trade_details = Column(Text, nullable=True)  # JSON array
    
    created_at = Column(DateTime(timezone=True), default=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_backtest_symbol_strategy', 'symbol', 'strategy_name'),
        Index('idx_backtest_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<BacktestResult(id={self.id}, name={self.name}, return={self.total_return:.2f}%)>"