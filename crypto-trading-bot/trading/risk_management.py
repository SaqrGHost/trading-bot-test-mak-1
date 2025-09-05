"""
Risk Management System
Advanced risk management with position sizing, stop losses, and portfolio protection
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from datetime import timedelta
import pytz
from dataclasses import dataclass

from database.models import Position, OrderSide, PositionStatus
from database.db_manager import DatabaseManager
from utils.helpers import safe_divide, format_number, format_percentage

@dataclass
class RiskParameters:
    """Risk management parameters"""
    max_risk_per_trade: float = 0.02  # 2% of account
    max_daily_risk: float = 0.05      # 5% of account daily
    max_portfolio_risk: float = 0.20  # 20% of account total
    max_positions: int = 10           # Maximum concurrent positions
    max_correlation: float = 0.7      # Maximum position correlation
    stop_loss_atr_multiplier: float = 2.0
    take_profit_atr_multiplier: float = 3.0
    trailing_stop_atr_multiplier: float = 1.5
    min_risk_reward_ratio: float = 1.5

@dataclass
class PositionRisk:
    """Individual position risk metrics"""
    symbol: str
    size: float
    entry_price: float
    current_price: float
    stop_loss: float
    take_profit: Optional[float]
    risk_amount: float
    risk_percentage: float
    unrealized_pnl: float
    unrealized_pnl_percentage: float
    max_adverse_excursion: float
    max_favorable_excursion: float
    time_in_position: timedelta

class RiskManager:
    """Advanced risk management system"""
    
    def __init__(self, config, db_manager: DatabaseManager):
        self.config = config
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
        
        # Risk parameters from config
        self.risk_params = RiskParameters(
            max_risk_per_trade=config.trading.RISK_PER_TRADE,
            max_daily_risk=config.trading.MAX_DAILY_LOSS,
            stop_loss_atr_multiplier=2.0,
            take_profit_atr_multiplier=3.0
        )
        
        # Portfolio state
        self.current_balance = 0.0
        self.daily_pnl = 0.0
        self.total_risk_exposure = 0.0
        self.position_correlations = {}
        
        # Risk events tracking
        self.risk_events = []
        self.last_risk_check = datetime.now(pytz.UTC)
        
    async def update_account_balance(self, balance: float):
        """Update current account balance"""
        self.current_balance = balance
        self.logger.debug(f"Account balance updated: {format_number(balance)} USDT")
    
    def calculate_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss_price: float,
        risk_percentage: Optional[float] = None
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Calculate optimal position size based on risk management
        
        Returns:
            Tuple of (position_size, risk_info)
        """
        try:
            if risk_percentage is None:
                risk_percentage = self.risk_params.max_risk_per_trade
            
            # Calculate risk amount
            risk_amount = account_balance * risk_percentage
            
            # Calculate price difference (risk per unit)
            price_diff = abs(entry_price - stop_loss_price)
            
            if price_diff <= 0:
                return 0.0, {'error': 'Invalid stop loss price'}
            
            # Calculate position size
            position_size = risk_amount / price_diff
            
            # Calculate position value
            position_value = position_size * entry_price
            
            # Validate position size constraints
            validation = self._validate_position_size(
                position_size, position_value, account_balance, risk_amount
            )
            
            if not validation['valid']:
                return 0.0, validation
            
            risk_info = {
                'position_size': position_size,
                'position_value': position_value,
                'risk_amount': risk_amount,
                'risk_percentage': risk_percentage * 100,
                'stop_distance': price_diff,
                'stop_distance_percentage': (price_diff / entry_price) * 100,
                'max_loss': risk_amount,
                'leverage_used': position_value / account_balance
            }
            
            return position_size, risk_info
            
        except Exception as e:
            self.logger.error(f"Error calculating position size: {e}")
            return 0.0, {'error': str(e)}
    
    def _validate_position_size(
        self,
        position_size: float,
        position_value: float,
        account_balance: float,
        risk_amount: float
    ) -> Dict[str, Any]:
        """Validate position size against risk constraints"""
        
        # Check minimum trade amount
        min_trade_amount = self.config.trading.MIN_TRADE_AMOUNT
        if position_value < min_trade_amount:
            return {
                'valid': False,
                'reason': f'Position value {format_number(position_value)} below minimum {min_trade_amount}',
                'suggested_action': 'Increase position size or skip trade'
            }
        
        # Check if we have enough balance
        if position_value > account_balance:
            return {
                'valid': False,
                'reason': f'Position value {format_number(position_value)} exceeds balance {format_number(account_balance)}',
                'suggested_action': 'Reduce position size'
            }
        
        # Check maximum risk per trade
        max_risk_amount = account_balance * self.risk_params.max_risk_per_trade
        if risk_amount > max_risk_amount:
            return {
                'valid': False,
                'reason': f'Risk amount {format_number(risk_amount)} exceeds maximum {format_number(max_risk_amount)}',
                'suggested_action': 'Reduce risk percentage or adjust stop loss'
            }
        
        return {'valid': True}
    
    def calculate_stop_loss(
        self,
        entry_price: float,
        side: OrderSide,
        atr: float,
        market_data: Optional[Dict] = None
    ) -> Tuple[float, str]:
        """
        Calculate optimal stop loss price
        
        Returns:
            Tuple of (stop_loss_price, method_used)
        """
        try:
            # ATR-based stop loss
            atr_stop = self._calculate_atr_stop_loss(entry_price, side, atr)
            
            # Percentage-based stop loss
            pct_stop = self._calculate_percentage_stop_loss(entry_price, side)
            
            # Support/Resistance-based stop loss
            sr_stop = None
            if market_data:
                sr_stop = self._calculate_sr_stop_loss(entry_price, side, market_data)
            
            # Choose the most conservative (closest) stop loss
            stops = [('atr', atr_stop), ('percentage', pct_stop)]
            if sr_stop:
                stops.append(('support_resistance', sr_stop))
            
            if side == OrderSide.BUY:
                # For long positions, use the highest stop loss (least risk)
                best_stop = max(stops, key=lambda x: x[1])
            else:
                # For short positions, use the lowest stop loss (least risk)
                best_stop = min(stops, key=lambda x: x[1])
            
            return best_stop[1], best_stop[0]
            
        except Exception as e:
            self.logger.error(f"Error calculating stop loss: {e}")
            # Fallback to percentage-based stop
            return self._calculate_percentage_stop_loss(entry_price, side), 'fallback'
    
    def _calculate_atr_stop_loss(self, entry_price: float, side: OrderSide, atr: float) -> float:
        """Calculate ATR-based stop loss"""
        multiplier = self.risk_params.stop_loss_atr_multiplier
        
        if side == OrderSide.BUY:
            return entry_price - (atr * multiplier)
        else:
            return entry_price + (atr * multiplier)
    
    def _calculate_percentage_stop_loss(self, entry_price: float, side: OrderSide) -> float:
        """Calculate percentage-based stop loss"""
        stop_pct = self.config.trading.STOP_LOSS_PCT
        
        if side == OrderSide.BUY:
            return entry_price * (1 - stop_pct)
        else:
            return entry_price * (1 + stop_pct)
    
    def _calculate_sr_stop_loss(
        self,
        entry_price: float,
        side: OrderSide,
        market_data: Dict
    ) -> Optional[float]:
        """Calculate support/resistance-based stop loss"""
        try:
            support_resistance = market_data.get('support_resistance', {})
            
            if side == OrderSide.BUY:
                # For long positions, place stop below nearest support
                support = support_resistance.get('nearest_support')
                if support and support < entry_price:
                    return support * 0.995  # 0.5% below support
            else:
                # For short positions, place stop above nearest resistance
                resistance = support_resistance.get('nearest_resistance')
                if resistance and resistance > entry_price:
                    return resistance * 1.005  # 0.5% above resistance
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error calculating S/R stop loss: {e}")
            return None
    
    def calculate_take_profit(
        self,
        entry_price: float,
        stop_loss: float,
        side: OrderSide,
        atr: float,
        min_reward_ratio: Optional[float] = None
    ) -> Tuple[float, float]:
        """
        Calculate take profit based on risk-reward ratio
        
        Returns:
            Tuple of (take_profit_price, risk_reward_ratio)
        """
        try:
            if min_reward_ratio is None:
                min_reward_ratio = self.risk_params.min_risk_reward_ratio
            
            # Calculate risk amount
            risk = abs(entry_price - stop_loss)
            
            # Calculate minimum reward needed
            min_reward = risk * min_reward_ratio
            
            # ATR-based take profit
            atr_multiplier = self.risk_params.take_profit_atr_multiplier
            
            if side == OrderSide.BUY:
                atr_tp = entry_price + (atr * atr_multiplier)
                min_tp = entry_price + min_reward
                take_profit = max(atr_tp, min_tp)
            else:
                atr_tp = entry_price - (atr * atr_multiplier)
                min_tp = entry_price - min_reward
                take_profit = min(atr_tp, min_tp)
            
            # Calculate actual risk-reward ratio
            actual_reward = abs(take_profit - entry_price)
            risk_reward_ratio = safe_divide(actual_reward, risk, 0)
            
            return take_profit, risk_reward_ratio
            
        except Exception as e:
            self.logger.error(f"Error calculating take profit: {e}")
            # Fallback calculation
            risk = abs(entry_price - stop_loss)
            if side == OrderSide.BUY:
                return entry_price + (risk * 2.0), 2.0
            else:
                return entry_price - (risk * 2.0), 2.0
    
    async def assess_portfolio_risk(self) -> Dict[str, Any]:
        """Assess current portfolio risk exposure"""
        try:
            # Get all open positions
            open_positions = self.db_manager.get_open_positions()
            
            if not open_positions:
                return {
                    'total_positions': 0,
                    'total_risk_amount': 0.0,
                    'total_risk_percentage': 0.0,
                    'daily_pnl': self.daily_pnl,
                    'risk_status': 'SAFE'
                }
            
            # Calculate position risks
            position_risks = []
            total_risk_amount = 0.0
            total_unrealized_pnl = 0.0
            
            for position in open_positions:
                risk = await self._assess_position_risk(position)
                if risk:
                    position_risks.append(risk)
                    total_risk_amount += risk.risk_amount
                    total_unrealized_pnl += risk.unrealized_pnl
            
            # Calculate portfolio metrics
            total_risk_percentage = safe_divide(total_risk_amount, self.current_balance, 0) * 100
            
            # Determine risk status
            risk_status = self._determine_risk_status(
                total_risk_percentage, self.daily_pnl, total_unrealized_pnl
            )
            
            # Calculate diversification metrics
            diversification = self._calculate_diversification(position_risks)
            
            return {
                'total_positions': len(open_positions),
                'position_risks': position_risks,
                'total_risk_amount': total_risk_amount,
                'total_risk_percentage': total_risk_percentage,
                'total_unrealized_pnl': total_unrealized_pnl,
                'daily_pnl': self.daily_pnl,
                'risk_status': risk_status,
                'diversification': diversification,
                'max_positions_allowed': self.risk_params.max_positions,
                'max_risk_allowed': self.risk_params.max_portfolio_risk * 100
            }
            
        except Exception as e:
            self.logger.error(f"Error assessing portfolio risk: {e}")
            return {'error': str(e)}
    
    async def _assess_position_risk(self, position: Position) -> Optional[PositionRisk]:
        """Assess risk for individual position"""
        try:
            # Calculate time in position
            current_time = datetime.now(pytz.UTC)
            time_in_position = current_time - position.created_at
            
            # Calculate risk amount (max potential loss)
            if position.stop_loss:
                risk_amount = abs(position.entry_price - position.stop_loss) * position.remaining_quantity
            else:
                # Use default stop loss percentage
                default_stop_pct = self.config.trading.STOP_LOSS_PCT
                if position.side == OrderSide.BUY:
                    implied_stop = position.entry_price * (1 - default_stop_pct)
                else:
                    implied_stop = position.entry_price * (1 + default_stop_pct)
                risk_amount = abs(position.entry_price - implied_stop) * position.remaining_quantity
            
            # Calculate risk percentage
            position_value = position.entry_price * position.remaining_quantity
            risk_percentage = safe_divide(risk_amount, self.current_balance, 0) * 100
            
            # Calculate unrealized P&L percentage
            unrealized_pnl_pct = safe_divide(position.unrealized_pnl, position_value, 0) * 100
            
            return PositionRisk(
                symbol=position.symbol,
                size=position.remaining_quantity,
                entry_price=position.entry_price,
                current_price=0.0,  # Would be updated with current market price
                stop_loss=position.stop_loss or 0.0,
                take_profit=position.take_profit,
                risk_amount=risk_amount,
                risk_percentage=risk_percentage,
                unrealized_pnl=position.unrealized_pnl,
                unrealized_pnl_percentage=unrealized_pnl_pct,
                max_adverse_excursion=abs(min(0, position.max_drawdown)),
                max_favorable_excursion=max(0, position.max_profit),
                time_in_position=time_in_position
            )
            
        except Exception as e:
            self.logger.error(f"Error assessing position risk for {position.symbol}: {e}")
            return None
    
    def _determine_risk_status(
        self,
        total_risk_percentage: float,
        daily_pnl: float,
        unrealized_pnl: float
    ) -> str:
        """Determine overall portfolio risk status"""
        
        # Check risk percentage limits
        if total_risk_percentage > self.risk_params.max_portfolio_risk * 100:
            return 'CRITICAL'
        elif total_risk_percentage > (self.risk_params.max_portfolio_risk * 0.8) * 100:
            return 'HIGH'
        
        # Check daily P&L limits
        daily_loss_limit = self.current_balance * self.risk_params.max_daily_risk
        if daily_pnl < -daily_loss_limit:
            return 'CRITICAL'
        elif daily_pnl < -(daily_loss_limit * 0.8):
            return 'HIGH'
        
        # Check unrealized P&L
        if unrealized_pnl < -(self.current_balance * 0.1):  # 10% unrealized loss
            return 'HIGH'
        elif unrealized_pnl < -(self.current_balance * 0.05):  # 5% unrealized loss
            return 'MODERATE'
        
        return 'SAFE'
    
    def _calculate_diversification(self, position_risks: List[PositionRisk]) -> Dict[str, Any]:
        """Calculate portfolio diversification metrics"""
        try:
            if not position_risks:
                return {'symbol_count': 0, 'concentration_score': 0.0}
            
            # Calculate position concentration
            total_risk = sum(pos.risk_amount for pos in position_risks)
            
            if total_risk > 0:
                # Calculate Herfindahl-Hirschman Index for concentration
                risk_shares = [pos.risk_amount / total_risk for pos in position_risks]
                hhi = sum(share ** 2 for share in risk_shares)
                concentration_score = hhi  # 0 = perfectly diversified, 1 = concentrated
            else:
                concentration_score = 0.0
            
            # Symbol analysis
            symbols = [pos.symbol for pos in position_risks]
            unique_symbols = len(set(symbols))
            
            # Asset type analysis (simplified - assume all crypto pairs)
            base_assets = []
            for pos in position_risks:
                if 'USDT' in pos.symbol:
                    base_asset = pos.symbol.replace('USDT', '')
                    base_assets.append(base_asset)
            
            unique_base_assets = len(set(base_assets))
            
            return {
                'total_positions': len(position_risks),
                'unique_symbols': unique_symbols,
                'unique_base_assets': unique_base_assets,
                'concentration_score': concentration_score,
                'diversification_rating': self._get_diversification_rating(concentration_score, unique_symbols)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating diversification: {e}")
            return {'error': str(e)}
    
    def _get_diversification_rating(self, concentration_score: float, unique_symbols: int) -> str:
        """Get diversification rating"""
        if unique_symbols >= 8 and concentration_score < 0.2:
            return 'EXCELLENT'
        elif unique_symbols >= 5 and concentration_score < 0.3:
            return 'GOOD'
        elif unique_symbols >= 3 and concentration_score < 0.5:
            return 'MODERATE'
        else:
            return 'POOR'
    
    async def check_trade_approval(
        self,
        symbol: str,
        side: OrderSide,
        position_size: float,
        entry_price: float,
        stop_loss: Optional[float] = None
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Check if a trade should be approved based on risk management rules
        
        Returns:
            Tuple of (approved, reason, risk_analysis)
        """
        try:
            # Calculate position risk
            if stop_loss:
                risk_amount = abs(entry_price - stop_loss) * position_size
            else:
                # Use default stop loss
                default_stop_pct = self.config.trading.STOP_LOSS_PCT
                if side == OrderSide.BUY:
                    implied_stop = entry_price * (1 - default_stop_pct)
                else:
                    implied_stop = entry_price * (1 + default_stop_pct)
                risk_amount = abs(entry_price - implied_stop) * position_size
                stop_loss = implied_stop
            
            position_value = position_size * entry_price
            risk_percentage = safe_divide(risk_amount, self.current_balance, 0) * 100
            
            risk_analysis = {
                'position_size': position_size,
                'position_value': position_value,
                'risk_amount': risk_amount,
                'risk_percentage': risk_percentage,
                'stop_loss': stop_loss
            }
            
            # Check individual position limits
            max_risk_pct = self.risk_params.max_risk_per_trade * 100
            if risk_percentage > max_risk_pct:
                return False, f"Risk {risk_percentage:.2f}% exceeds maximum {max_risk_pct:.2f}%", risk_analysis
            
            # Check minimum trade amount
            if position_value < self.config.trading.MIN_TRADE_AMOUNT:
                return False, f"Position value {format_number(position_value)} below minimum", risk_analysis
            
            # Check if we have sufficient balance
            if position_value > self.current_balance:
                return False, f"Insufficient balance for position", risk_analysis
            
            # Get current portfolio risk
            portfolio_risk = await self.assess_portfolio_risk()
            
            # Check maximum positions limit
            current_positions = portfolio_risk.get('total_positions', 0)
            if current_positions >= self.risk_params.max_positions:
                return False, f"Maximum positions limit ({self.risk_params.max_positions}) reached", risk_analysis
            
            # Check portfolio risk limit
            current_portfolio_risk = portfolio_risk.get('total_risk_percentage', 0)
            new_portfolio_risk = current_portfolio_risk + risk_percentage
            max_portfolio_risk = self.risk_params.max_portfolio_risk * 100
            
            if new_portfolio_risk > max_portfolio_risk:
                return False, f"Portfolio risk would exceed limit ({max_portfolio_risk:.1f}%)", risk_analysis
            
            # Check daily loss limit
            daily_pnl = portfolio_risk.get('daily_pnl', 0)
            daily_loss_limit = self.current_balance * self.risk_params.max_daily_risk
            
            if daily_pnl < -daily_loss_limit:
                return False, "Daily loss limit already reached", risk_analysis
            
            # Check if we already have a position in this symbol
            open_positions = self.db_manager.get_open_positions(symbol)
            if open_positions:
                return False, f"Already have open position in {symbol}", risk_analysis
            
            # All checks passed
            risk_analysis['portfolio_risk_before'] = current_portfolio_risk
            risk_analysis['portfolio_risk_after'] = new_portfolio_risk
            risk_analysis['daily_pnl'] = daily_pnl
            
            return True, "Trade approved", risk_analysis
            
        except Exception as e:
            self.logger.error(f"Error checking trade approval: {e}")
            return False, f"Risk check error: {str(e)}", {}
    
    async def update_trailing_stops(self) -> List[Dict[str, Any]]:
        """Update trailing stop losses for open positions"""
        try:
            open_positions = self.db_manager.get_open_positions()
            trailing_updates = []
            
            for position in open_positions:
                # Skip if no stop loss or position too new
                if not position.stop_loss:
                    continue
                
                # Check if position is profitable enough for trailing stop
                if position.side == OrderSide.BUY:
                    # For long positions, only trail if price is above entry
                    if position.unrealized_pnl <= 0:
                        continue
                else:
                    # For short positions, only trail if price is below entry
                    if position.unrealized_pnl <= 0:
                        continue
                
                # Calculate new trailing stop (this would need current price in real implementation)
                # For demo purposes, we'll simulate this
                
                update_info = {
                    'position_id': position.id,
                    'symbol': position.symbol,
                    'current_stop': position.stop_loss,
                    'updated': False,
                    'reason': 'No update needed'
                }
                
                trailing_updates.append(update_info)
            
            return trailing_updates
            
        except Exception as e:
            self.logger.error(f"Error updating trailing stops: {e}")
            return []
    
    def get_risk_summary(self) -> Dict[str, Any]:
        """Get comprehensive risk management summary"""
        try:
            return {
                'risk_parameters': {
                    'max_risk_per_trade': self.risk_params.max_risk_per_trade * 100,
                    'max_daily_risk': self.risk_params.max_daily_risk * 100,
                    'max_portfolio_risk': self.risk_params.max_portfolio_risk * 100,
                    'max_positions': self.risk_params.max_positions,
                    'min_risk_reward_ratio': self.risk_params.min_risk_reward_ratio
                },
                'current_state': {
                    'account_balance': self.current_balance,
                    'daily_pnl': self.daily_pnl,
                    'total_risk_exposure': self.total_risk_exposure,
                    'last_risk_check': self.last_risk_check.isoformat()
                },
                'risk_events_today': len([
                    event for event in self.risk_events 
                    if event['timestamp'].date() == datetime.now().date()
                ])
            }
            
        except Exception as e:
            self.logger.error(f"Error getting risk summary: {e}")
            return {'error': str(e)}
    
    def log_risk_event(self, event_type: str, description: str, severity: str = 'INFO'):
        """Log a risk management event"""
        try:
            event = {
                'timestamp': datetime.now(pytz.UTC),
                'type': event_type,
                'description': description,
                'severity': severity
            }
            
            self.risk_events.append(event)
            
            # Keep only last 1000 events
            self.risk_events = self.risk_events[-1000:]
            
            # Log to file
            log_func = getattr(self.logger, severity.lower(), self.logger.info)
            log_func(f"RISK EVENT [{event_type}]: {description}")
            
        except Exception as e:
            self.logger.error(f"Error logging risk event: {e}")