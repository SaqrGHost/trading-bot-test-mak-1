"""
Signal Analyzer - Technical Analysis Engine
Advanced technical analysis with multiple indicators and signal generation
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import pytz
import talib

from database.models import SignalType
from utils.helpers import safe_divide, calculate_atr, calculate_vwap

class TechnicalIndicators:
    """Technical indicators calculation class"""
    
    @staticmethod
    def ema(prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Exponential Moving Average"""
        return talib.EMA(prices, timeperiod=period)
    
    @staticmethod
    def sma(prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Simple Moving Average"""
        return talib.SMA(prices, timeperiod=period)
    
    @staticmethod
    def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Relative Strength Index"""
        return talib.RSI(prices, timeperiod=period)
    
    @staticmethod
    def macd(prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        return talib.MACD(prices, fastperiod=fast, slowperiod=slow, signalperiod=signal)
    
    @staticmethod
    def bollinger_bands(prices: np.ndarray, period: int = 20, std_dev: float = 2.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Calculate Bollinger Bands"""
        return talib.BBANDS(prices, timeperiod=period, nbdevup=std_dev, nbdevdn=std_dev, matype=0)
    
    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Average True Range"""
        return talib.ATR(high, low, close, timeperiod=period)
    
    @staticmethod
    def stochastic(high: np.ndarray, low: np.ndarray, close: np.ndarray, 
                  k_period: int = 14, d_period: int = 3) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate Stochastic Oscillator"""
        return talib.STOCH(high, low, close, fastk_period=k_period, slowk_period=d_period, slowd_period=d_period)
    
    @staticmethod
    def williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Williams %R"""
        return talib.WILLR(high, low, close, timeperiod=period)
    
    @staticmethod
    def cci(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Commodity Channel Index"""
        return talib.CCI(high, low, close, timeperiod=period)
    
    @staticmethod
    def adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Average Directional Index"""
        return talib.ADX(high, low, close, timeperiod=period)
    
    @staticmethod
    def obv(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        """Calculate On-Balance Volume"""
        return talib.OBV(close, volume)

class PatternRecognition:
    """Candlestick pattern recognition"""
    
    @staticmethod
    def doji(open_prices: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Detect Doji patterns"""
        return talib.CDLDOJI(open_prices, high, low, close)
    
    @staticmethod
    def hammer(open_prices: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Detect Hammer patterns"""
        return talib.CDLHAMMER(open_prices, high, low, close)
    
    @staticmethod
    def shooting_star(open_prices: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Detect Shooting Star patterns"""
        return talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
    
    @staticmethod
    def engulfing_bullish(open_prices: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Detect Bullish Engulfing patterns"""
        return talib.CDLENGULFING(open_prices, high, low, close)
    
    @staticmethod
    def morning_star(open_prices: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Detect Morning Star patterns"""
        return talib.CDLMORNINGSTAR(open_prices, high, low, close)

class MultiTimeframeAnalysis:
    """Multi-timeframe analysis for better signal confirmation"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def analyze_trend_alignment(self, data_1m: pd.DataFrame, data_5m: pd.DataFrame, 
                              data_15m: pd.DataFrame) -> Dict[str, Any]:
        """Analyze trend alignment across multiple timeframes"""
        try:
            trends = {}
            
            for timeframe, data in [('1m', data_1m), ('5m', data_5m), ('15m', data_15m)]:
                if data.empty or len(data) < 50:
                    trends[timeframe] = 'neutral'
                    continue
                
                # Calculate EMAs
                ema_9 = TechnicalIndicators.ema(data['close'].values, 9)
                ema_21 = TechnicalIndicators.ema(data['close'].values, 21)
                
                if np.isnan(ema_9[-1]) or np.isnan(ema_21[-1]):
                    trends[timeframe] = 'neutral'
                    continue
                
                # Determine trend
                if ema_9[-1] > ema_21[-1]:
                    if data['close'].iloc[-1] > ema_9[-1]:
                        trends[timeframe] = 'strong_bullish'
                    else:
                        trends[timeframe] = 'bullish'
                elif ema_9[-1] < ema_21[-1]:
                    if data['close'].iloc[-1] < ema_9[-1]:
                        trends[timeframe] = 'strong_bearish'
                    else:
                        trends[timeframe] = 'bearish'
                else:
                    trends[timeframe] = 'neutral'
            
            # Calculate alignment score
            bullish_count = sum(1 for trend in trends.values() if 'bullish' in trend)
            bearish_count = sum(1 for trend in trends.values() if 'bearish' in trend)
            
            alignment_score = (bullish_count - bearish_count) / len(trends)
            
            return {
                'trends': trends,
                'alignment_score': alignment_score,
                'overall_trend': self._determine_overall_trend(trends)
            }
            
        except Exception as e:
            self.logger.error(f"Error in trend alignment analysis: {e}")
            return {'trends': {}, 'alignment_score': 0, 'overall_trend': 'neutral'}
    
    def _determine_overall_trend(self, trends: Dict[str, str]) -> str:
        """Determine overall trend from individual timeframe trends"""
        bullish_signals = sum(1 for trend in trends.values() if 'bullish' in trend)
        bearish_signals = sum(1 for trend in trends.values() if 'bearish' in trend)
        
        if bullish_signals >= 2:
            return 'bullish'
        elif bearish_signals >= 2:
            return 'bearish'
        else:
            return 'neutral'

class SignalAnalyzer:
    """Advanced signal analyzer with multiple technical indicators"""
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.indicators = TechnicalIndicators()
        self.patterns = PatternRecognition()
        self.mtf_analyzer = MultiTimeframeAnalysis()
        
        # Signal thresholds
        self.rsi_overbought = config.strategy.RSI_OVERBOUGHT
        self.rsi_oversold = config.strategy.RSI_OVERSOLD
        self.volume_threshold = config.strategy.VOLUME_THRESHOLD
        
    async def analyze_symbol(self, symbol: str, data_1m: pd.DataFrame, 
                           data_5m: pd.DataFrame, data_15m: pd.DataFrame) -> Dict[str, Any]:
        """Comprehensive analysis of a symbol across multiple timeframes"""
        try:
            if data_1m.empty or len(data_1m) < 100:
                return self._create_empty_analysis(symbol)
            
            # Primary analysis on 1m data
            primary_analysis = await self._analyze_timeframe(data_1m, '1m')
            
            # Multi-timeframe trend analysis
            mtf_analysis = self.mtf_analyzer.analyze_trend_alignment(data_1m, data_5m, data_15m)
            
            # Volume analysis
            volume_analysis = self._analyze_volume(data_1m)
            
            # Market structure analysis
            market_structure = self._analyze_market_structure(data_1m)
            
            # Generate final signal
            signal_result = self._generate_signal(
                primary_analysis, mtf_analysis, volume_analysis, market_structure
            )
            
            return {
                'symbol': symbol,
                'timestamp': datetime.now(pytz.UTC),
                'timeframe': '1m',
                'signal': signal_result['signal'],
                'confidence': signal_result['confidence'],
                'entry_price': float(data_1m['close'].iloc[-1]),
                'indicators': primary_analysis['indicators'],
                'mtf_analysis': mtf_analysis,
                'volume_analysis': volume_analysis,
                'market_structure': market_structure,
                'reasons': signal_result['reasons'],
                'risk_reward': signal_result.get('risk_reward', {}),
                'stop_loss': signal_result.get('stop_loss'),
                'take_profit': signal_result.get('take_profit')
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
            return self._create_empty_analysis(symbol)
    
    async def _analyze_timeframe(self, data: pd.DataFrame, timeframe: str) -> Dict[str, Any]:
        """Analyze single timeframe data"""
        try:
            close = data['close'].values
            high = data['high'].values
            low = data['low'].values
            volume = data['volume'].values
            open_prices = data['open'].values
            
            # Calculate all indicators
            indicators = {}
            
            # Moving Averages
            indicators['ema_9'] = self.indicators.ema(close, 9)
            indicators['ema_21'] = self.indicators.ema(close, 21)
            indicators['ema_50'] = self.indicators.ema(close, 50)
            
            # Oscillators
            indicators['rsi'] = self.indicators.rsi(close, 14)
            indicators['stoch_k'], indicators['stoch_d'] = self.indicators.stochastic(high, low, close)
            indicators['williams_r'] = self.indicators.williams_r(high, low, close)
            indicators['cci'] = self.indicators.cci(high, low, close)
            
            # MACD
            indicators['macd'], indicators['macd_signal'], indicators['macd_histogram'] = \
                self.indicators.macd(close)
            
            # Bollinger Bands
            indicators['bb_upper'], indicators['bb_middle'], indicators['bb_lower'] = \
                self.indicators.bollinger_bands(close)
            
            # Volatility
            indicators['atr'] = self.indicators.atr(high, low, close)
            
            # Volume
            indicators['obv'] = self.indicators.obv(close, volume)
            
            # Trend strength
            indicators['adx'] = self.indicators.adx(high, low, close)
            
            # VWAP (custom calculation)
            if len(close) >= 20:
                typical_price = (high + low + close) / 3
                vwap_values = []
                cumulative_tpv = 0
                cumulative_volume = 0
                
                for i in range(len(typical_price)):
                    if i >= 20:  # Start VWAP calculation after 20 periods
                        start_idx = max(0, i - 20)
                        cumulative_tpv = sum(typical_price[start_idx:i+1] * volume[start_idx:i+1])
                        cumulative_volume = sum(volume[start_idx:i+1])
                        
                        if cumulative_volume > 0:
                            vwap = cumulative_tpv / cumulative_volume
                        else:
                            vwap = typical_price[i]
                    else:
                        vwap = typical_price[i]
                    
                    vwap_values.append(vwap)
                
                indicators['vwap'] = np.array(vwap_values)
            else:
                indicators['vwap'] = close.copy()
            
            # Pattern recognition
            patterns = {}
            patterns['doji'] = self.patterns.doji(open_prices, high, low, close)
            patterns['hammer'] = self.patterns.hammer(open_prices, high, low, close)
            patterns['shooting_star'] = self.patterns.shooting_star(open_prices, high, low, close)
            patterns['engulfing'] = self.patterns.engulfing_bullish(open_prices, high, low, close)
            
            return {
                'indicators': indicators,
                'patterns': patterns,
                'current_price': float(close[-1]),
                'volume': float(volume[-1])
            }
            
        except Exception as e:
            self.logger.error(f"Error in timeframe analysis: {e}")
            return {'indicators': {}, 'patterns': {}, 'current_price': 0, 'volume': 0}
    
    def _analyze_volume(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze volume patterns"""
        try:
            volume = data['volume'].values
            close = data['close'].values
            
            if len(volume) < 20:
                return {'volume_trend': 'neutral', 'volume_spike': False, 'volume_ratio': 1.0}
            
            # Calculate volume moving average
            volume_ma = np.mean(volume[-20:])
            current_volume = volume[-1]
            volume_ratio = safe_divide(current_volume, volume_ma, 1.0)
            
            # Volume trend (last 5 periods)
            if len(volume) >= 5:
                recent_volume = np.mean(volume[-5:])
                previous_volume = np.mean(volume[-10:-5]) if len(volume) >= 10 else recent_volume
                
                volume_change = safe_divide(recent_volume - previous_volume, previous_volume, 0) * 100
                
                if volume_change > 20:
                    volume_trend = 'increasing'
                elif volume_change < -20:
                    volume_trend = 'decreasing'
                else:
                    volume_trend = 'neutral'
            else:
                volume_trend = 'neutral'
            
            # Volume spike detection
            volume_spike = volume_ratio > self.volume_threshold
            
            # Price-volume relationship
            price_change = safe_divide(close[-1] - close[-2], close[-2], 0) * 100 if len(close) >= 2 else 0
            
            if price_change > 0 and volume_spike:
                pv_relationship = 'bullish_confirmation'
            elif price_change < 0 and volume_spike:
                pv_relationship = 'bearish_confirmation'
            elif abs(price_change) > 0.5 and not volume_spike:
                pv_relationship = 'weak_move'
            else:
                pv_relationship = 'neutral'
            
            return {
                'volume_trend': volume_trend,
                'volume_spike': volume_spike,
                'volume_ratio': volume_ratio,
                'pv_relationship': pv_relationship,
                'current_volume': float(current_volume),
                'avg_volume': float(volume_ma)
            }
            
        except Exception as e:
            self.logger.error(f"Error in volume analysis: {e}")
            return {'volume_trend': 'neutral', 'volume_spike': False, 'volume_ratio': 1.0}
    
    def _analyze_market_structure(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze market structure (support/resistance, trends)"""
        try:
            high = data['high'].values
            low = data['low'].values
            close = data['close'].values
            
            if len(close) < 50:
                return {'trend': 'neutral', 'structure': 'ranging'}
            
            # Support and resistance levels
            support_resistance = self._find_support_resistance(high, low, close)
            
            # Trend analysis
            ema_20 = self.indicators.ema(close, 20)
            ema_50 = self.indicators.ema(close, 50)
            
            if not np.isnan(ema_20[-1]) and not np.isnan(ema_50[-1]):
                if ema_20[-1] > ema_50[-1] and close[-1] > ema_20[-1]:
                    trend = 'uptrend'
                elif ema_20[-1] < ema_50[-1] and close[-1] < ema_20[-1]:
                    trend = 'downtrend'
                else:
                    trend = 'sideways'
            else:
                trend = 'neutral'
            
            # Market structure (Higher Highs, Higher Lows, etc.)
            structure = self._analyze_swing_structure(high, low, close)
            
            return {
                'trend': trend,
                'structure': structure,
                'support_resistance': support_resistance
            }
            
        except Exception as e:
            self.logger.error(f"Error in market structure analysis: {e}")
            return {'trend': 'neutral', 'structure': 'ranging'}
    
    def _find_support_resistance(self, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> Dict:
        """Find key support and resistance levels"""
        try:
            current_price = close[-1]
            
            # Simple pivot point calculation
            recent_high = np.max(high[-20:])
            recent_low = np.min(low[-20:])
            
            # Find nearest support and resistance
            resistance_levels = []
            support_levels = []
            
            # Look for local highs and lows
            for i in range(2, len(high) - 2):
                # Local high (resistance)
                if (high[i] > high[i-1] and high[i] > high[i-2] and 
                    high[i] > high[i+1] and high[i] > high[i+2]):
                    if high[i] > current_price:
                        resistance_levels.append(high[i])
                
                # Local low (support)
                if (low[i] < low[i-1] and low[i] < low[i-2] and 
                    low[i] < low[i+1] and low[i] < low[i+2]):
                    if low[i] < current_price:
                        support_levels.append(low[i])
            
            # Get closest levels
            nearest_resistance = min(resistance_levels) if resistance_levels else recent_high
            nearest_support = max(support_levels) if support_levels else recent_low
            
            return {
                'nearest_resistance': float(nearest_resistance),
                'nearest_support': float(nearest_support),
                'resistance_distance': ((nearest_resistance - current_price) / current_price) * 100,
                'support_distance': ((current_price - nearest_support) / current_price) * 100
            }
            
        except Exception as e:
            self.logger.error(f"Error finding support/resistance: {e}")
            return {'nearest_resistance': 0, 'nearest_support': 0}
    
    def _analyze_swing_structure(self, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> str:
        """Analyze swing structure for market phase"""
        try:
            if len(high) < 10:
                return 'insufficient_data'
            
            # Find recent swing highs and lows
            swing_highs = []
            swing_lows = []
            
            lookback = min(50, len(high) - 4)
            
            for i in range(2, lookback):
                # Swing high
                if (high[-(i+1)] > high[-(i+2)] and high[-(i+1)] > high[-(i)] and
                    high[-(i+1)] > high[-(i+3)] and high[-(i+1)] > high[-(i-1)]):
                    swing_highs.append((len(high) - (i+1), high[-(i+1)]))
                
                # Swing low
                if (low[-(i+1)] < low[-(i+2)] and low[-(i+1)] < low[-(i)] and
                    low[-(i+1)] < low[-(i+3)] and low[-(i+1)] < low[-(i-1)]):
                    swing_lows.append((len(high) - (i+1), low[-(i+1)]))
            
            # Analyze structure
            if len(swing_highs) >= 2 and len(swing_lows) >= 2:
                # Sort by time (most recent first)
                swing_highs.sort(key=lambda x: x[0], reverse=True)
                swing_lows.sort(key=lambda x: x[0], reverse=True)
                
                recent_high = swing_highs[0][1]
                previous_high = swing_highs[1][1] if len(swing_highs) > 1 else recent_high
                recent_low = swing_lows[0][1]
                previous_low = swing_lows[1][1] if len(swing_lows) > 1 else recent_low
                
                # Higher Highs, Higher Lows = Uptrend
                if recent_high > previous_high and recent_low > previous_low:
                    return 'higher_highs_higher_lows'
                # Lower Highs, Lower Lows = Downtrend
                elif recent_high < previous_high and recent_low < previous_low:
                    return 'lower_highs_lower_lows'
                # Mixed structure
                else:
                    return 'consolidation'
            
            return 'ranging'
            
        except Exception as e:
            self.logger.error(f"Error in swing structure analysis: {e}")
            return 'unknown'
    
    def _generate_signal(self, primary_analysis: Dict, mtf_analysis: Dict, 
                        volume_analysis: Dict, market_structure: Dict) -> Dict[str, Any]:
        """Generate final trading signal based on all analyses"""
        try:
            indicators = primary_analysis['indicators']
            current_price = primary_analysis['current_price']
            
            # Signal scoring system
            bullish_score = 0
            bearish_score = 0
            reasons = []
            
            # Get latest indicator values (handle NaN values)
            rsi = indicators.get('rsi', np.array([50]))[-1] if 'rsi' in indicators else 50
            macd = indicators.get('macd', np.array([0]))[-1] if 'macd' in indicators else 0
            macd_signal = indicators.get('macd_signal', np.array([0]))[-1] if 'macd_signal' in indicators else 0
            macd_histogram = indicators.get('macd_histogram', np.array([0]))[-1] if 'macd_histogram' in indicators else 0
            
            # Handle NaN values
            if np.isnan(rsi):
                rsi = 50
            if np.isnan(macd):
                macd = 0
            if np.isnan(macd_signal):
                macd_signal = 0
            if np.isnan(macd_histogram):
                macd_histogram = 0
            
            # RSI Analysis
            if rsi < self.rsi_oversold:
                bullish_score += 2
                reasons.append(f"RSI oversold ({rsi:.1f})")
            elif rsi > self.rsi_overbought:
                bearish_score += 2
                reasons.append(f"RSI overbought ({rsi:.1f})")
            
            # MACD Analysis
            if macd > macd_signal and macd_histogram > 0:
                bullish_score += 1
                reasons.append("MACD bullish crossover")
            elif macd < macd_signal and macd_histogram < 0:
                bearish_score += 1
                reasons.append("MACD bearish crossover")
            
            # Moving Average Analysis
            ema_9 = indicators.get('ema_9', np.array([current_price]))[-1]
            ema_21 = indicators.get('ema_21', np.array([current_price]))[-1]
            
            if not np.isnan(ema_9) and not np.isnan(ema_21):
                if current_price > ema_9 > ema_21:
                    bullish_score += 2
                    reasons.append("Price above EMAs (bullish alignment)")
                elif current_price < ema_9 < ema_21:
                    bearish_score += 2
                    reasons.append("Price below EMAs (bearish alignment)")
            
            # Bollinger Bands Analysis
            bb_upper = indicators.get('bb_upper', np.array([current_price]))[-1]
            bb_lower = indicators.get('bb_lower', np.array([current_price]))[-1]
            
            if not np.isnan(bb_upper) and not np.isnan(bb_lower):
                if current_price < bb_lower:
                    bullish_score += 1
                    reasons.append("Price below lower Bollinger Band")
                elif current_price > bb_upper:
                    bearish_score += 1
                    reasons.append("Price above upper Bollinger Band")
            
            # Multi-timeframe confirmation
            mtf_score = mtf_analysis.get('alignment_score', 0)
            if mtf_score > 0.5:
                bullish_score += 2
                reasons.append("Multi-timeframe bullish alignment")
            elif mtf_score < -0.5:
                bearish_score += 2
                reasons.append("Multi-timeframe bearish alignment")
            
            # Volume confirmation
            if volume_analysis.get('volume_spike') and volume_analysis.get('pv_relationship') == 'bullish_confirmation':
                bullish_score += 1
                reasons.append("Volume confirms bullish move")
            elif volume_analysis.get('volume_spike') and volume_analysis.get('pv_relationship') == 'bearish_confirmation':
                bearish_score += 1
                reasons.append("Volume confirms bearish move")
            
            # Market structure
            if market_structure.get('structure') == 'higher_highs_higher_lows':
                bullish_score += 1
                reasons.append("Bullish market structure")
            elif market_structure.get('structure') == 'lower_highs_lower_lows':
                bearish_score += 1
                reasons.append("Bearish market structure")
            
            # Determine final signal
            total_score = bullish_score + bearish_score
            if total_score == 0:
                signal = SignalType.HOLD
                confidence = 0.0
            else:
                if bullish_score > bearish_score:
                    signal = SignalType.BUY
                    confidence = min(bullish_score / (total_score + 2), 1.0)  # Max confidence is 1.0
                elif bearish_score > bullish_score:
                    signal = SignalType.SELL
                    confidence = min(bearish_score / (total_score + 2), 1.0)
                else:
                    signal = SignalType.HOLD
                    confidence = 0.0
            
            # Calculate risk/reward levels
            atr = indicators.get('atr', np.array([current_price * 0.01]))[-1]
            if np.isnan(atr):
                atr = current_price * 0.01
            
            risk_reward = self._calculate_risk_reward(current_price, signal, atr, market_structure)
            
            return {
                'signal': signal,
                'confidence': confidence,
                'bullish_score': bullish_score,
                'bearish_score': bearish_score,
                'reasons': reasons,
                'risk_reward': risk_reward,
                'stop_loss': risk_reward.get('stop_loss'),
                'take_profit': risk_reward.get('take_profit')
            }
            
        except Exception as e:
            self.logger.error(f"Error generating signal: {e}")
            return {
                'signal': SignalType.HOLD,
                'confidence': 0.0,
                'reasons': ['Error in signal generation'],
                'risk_reward': {}
            }
    
    def _calculate_risk_reward(self, current_price: float, signal: SignalType, 
                             atr: float, market_structure: Dict) -> Dict[str, Any]:
        """Calculate stop loss and take profit levels"""
        try:
            if signal == SignalType.HOLD:
                return {}
            
            # Use ATR for dynamic stop loss and take profit
            atr_multiplier_sl = 2.0  # Stop loss ATR multiplier
            atr_multiplier_tp = 3.0  # Take profit ATR multiplier
            
            # Adjust based on market structure
            support_resistance = market_structure.get('support_resistance', {})
            
            if signal == SignalType.BUY:
                # Stop loss below current price
                stop_loss = current_price - (atr * atr_multiplier_sl)
                
                # Adjust if we have support level
                nearest_support = support_resistance.get('nearest_support', 0)
                if nearest_support > 0 and nearest_support < current_price:
                    support_based_sl = nearest_support * 0.999  # Slightly below support
                    stop_loss = max(stop_loss, support_based_sl)  # Use the higher (closer) stop loss
                
                # Take profit above current price
                take_profit = current_price + (atr * atr_multiplier_tp)
                
                # Adjust if we have resistance level
                nearest_resistance = support_resistance.get('nearest_resistance', 0)
                if nearest_resistance > current_price:
                    resistance_based_tp = nearest_resistance * 0.999  # Slightly below resistance
                    take_profit = min(take_profit, resistance_based_tp)
                
            else:  # SELL signal
                # Stop loss above current price
                stop_loss = current_price + (atr * atr_multiplier_sl)
                
                # Adjust if we have resistance level
                nearest_resistance = support_resistance.get('nearest_resistance', 0)
                if nearest_resistance > 0 and nearest_resistance > current_price:
                    resistance_based_sl = nearest_resistance * 1.001  # Slightly above resistance
                    stop_loss = min(stop_loss, resistance_based_sl)
                
                # Take profit below current price
                take_profit = current_price - (atr * atr_multiplier_tp)
                
                # Adjust if we have support level
                nearest_support = support_resistance.get('nearest_support', 0)
                if nearest_support < current_price:
                    support_based_tp = nearest_support * 1.001  # Slightly above support
                    take_profit = max(take_profit, support_based_tp)
            
            # Calculate risk/reward ratio
            risk = abs(current_price - stop_loss)
            reward = abs(take_profit - current_price)
            risk_reward_ratio = safe_divide(reward, risk, 0)
            
            return {
                'stop_loss': round(stop_loss, 8),
                'take_profit': round(take_profit, 8),
                'risk_amount': round(risk, 8),
                'reward_amount': round(reward, 8),
                'risk_reward_ratio': round(risk_reward_ratio, 2),
                'atr_used': round(atr, 8)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating risk/reward: {e}")
            return {}
    
    def _create_empty_analysis(self, symbol: str) -> Dict[str, Any]:
        """Create empty analysis result for error cases"""
        return {
            'symbol': symbol,
            'timestamp': datetime.now(pytz.UTC),
            'timeframe': '1m',
            'signal': SignalType.HOLD,
            'confidence': 0.0,
            'entry_price': 0.0,
            'indicators': {},
            'mtf_analysis': {'alignment_score': 0, 'overall_trend': 'neutral'},
            'volume_analysis': {'volume_trend': 'neutral'},
            'market_structure': {'trend': 'neutral'},
            'reasons': ['Insufficient data'],
            'risk_reward': {}
        }