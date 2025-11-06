"""
Market regime detection for identifying high-edge trading opportunities.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

from data.models import MarketRegime, MarketData


@dataclass
class RegimeIndicators:
    """Market regime indicators"""
    vix: float
    vix_ma: float
    vix_percentile: float
    term_structure: float  # VIX9D/VIX ratio
    put_call_ratio: float
    spy_rsi: float
    spy_trend: str  # 'UP', 'DOWN', 'SIDEWAYS'
    earnings_season: bool
    
    
class MarketRegimeDetector:
    """Detect market regimes for optimal options trading timing"""
    
    def __init__(self, lookback_days: int = 252):
        """
        Initialize regime detector
        
        Args:
            lookback_days: Days to look back for calculating percentiles and moving averages
        """
        self.lookback_days = lookback_days
        self.vix_history: List[float] = []
        self.spy_history: List[float] = []
        self.timestamps: List[datetime] = []
        
    def add_market_data(self, market_data: MarketData):
        """Add new market data point for regime analysis"""
        self.vix_history.append(market_data.vix)
        self.spy_history.append(market_data.spy_price)
        self.timestamps.append(market_data.timestamp)
        
        # Keep only lookback period
        if len(self.vix_history) > self.lookback_days:
            self.vix_history.pop(0)
            self.spy_history.pop(0)
            self.timestamps.pop(0)
    
    def calculate_vix_percentile(self, current_vix: float) -> float:
        """Calculate VIX percentile over lookback period"""
        if len(self.vix_history) < 30:  # Need minimum history
            return 50.0
        
        vix_array = np.array(self.vix_history)
        percentile = (np.sum(vix_array <= current_vix) / len(vix_array)) * 100
        return percentile
    
    def calculate_spy_rsi(self, period: int = 14) -> float:
        """Calculate RSI for SPY"""
        if len(self.spy_history) < period + 1:
            return 50.0
        
        prices = np.array(self.spy_history[-period-1:])
        deltas = np.diff(prices)
        
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def detect_spy_trend(self, short_ma: int = 20, long_ma: int = 50) -> str:
        """Detect SPY trend using moving averages"""
        if len(self.spy_history) < long_ma:
            return 'SIDEWAYS'
        
        spy_array = np.array(self.spy_history)
        short_ma_val = np.mean(spy_array[-short_ma:])
        long_ma_val = np.mean(spy_array[-long_ma:])
        
        current_price = spy_array[-1]
        
        # Trend detection logic
        if current_price > short_ma_val > long_ma_val:
            return 'UP'
        elif current_price < short_ma_val < long_ma_val:
            return 'DOWN'
        else:
            return 'SIDEWAYS'
    
    def is_earnings_season(self, current_date: datetime) -> bool:
        """
        Determine if we're in earnings season
        
        Earnings seasons roughly:
        Q1: April - May
        Q2: July - August  
        Q3: October - November
        Q4: January - February
        """
        month = current_date.month
        
        earnings_months = {1, 2, 4, 5, 7, 8, 10, 11}
        return month in earnings_months
    
    def calculate_regime_indicators(self, current_data: MarketData) -> RegimeIndicators:
        """Calculate all regime indicators"""
        
        # VIX metrics
        vix_ma = np.mean(self.vix_history[-20:]) if len(self.vix_history) >= 20 else current_data.vix
        vix_percentile = self.calculate_vix_percentile(current_data.vix)
        
        # Term structure (simplified - would need VIX9D in real implementation)
        # For now, use a proxy based on recent VIX movement
        recent_vix_change = (current_data.vix / vix_ma - 1) * 100 if vix_ma > 0 else 0
        term_structure = 1.0 + (recent_vix_change / 100)  # Proxy ratio
        
        # Put/Call ratio (simplified - would need actual options data)
        # Higher VIX generally correlates with higher put/call ratio
        put_call_ratio = 0.8 + (current_data.vix - 15) * 0.02  # Rough proxy
        put_call_ratio = max(0.5, min(put_call_ratio, 2.0))  # Reasonable bounds
        
        # SPY metrics
        spy_rsi = self.calculate_spy_rsi()
        spy_trend = self.detect_spy_trend()
        
        # Earnings season
        earnings_season = self.is_earnings_season(current_data.timestamp)
        
        return RegimeIndicators(
            vix=current_data.vix,
            vix_ma=vix_ma,
            vix_percentile=vix_percentile,
            term_structure=term_structure,
            put_call_ratio=put_call_ratio,
            spy_rsi=spy_rsi,
            spy_trend=spy_trend,
            earnings_season=earnings_season
        )
    
    def classify_regime(self, indicators: RegimeIndicators) -> MarketRegime:
        """
        Classify market regime based on indicators
        
        High-edge conditions:
        1. Elevated VIX (above 70th percentile or absolute > 25)
        2. Steep term structure (backwardation - high near-term IV)
        3. High put/call ratio indicating fear
        4. Not in strong uptrend (RSI not overbought in uptrend)
        5. Earnings season can provide additional premium
        """
        
        # High VIX condition
        high_vix = indicators.vix > 25 or indicators.vix_percentile > 70
        
        # Market stress indicators
        market_stress = (
            indicators.put_call_ratio > 1.0 or  # Fear in market
            indicators.spy_trend == 'DOWN' or   # Downtrend
            (indicators.spy_rsi < 30 and indicators.spy_trend != 'UP')  # Oversold but not in uptrend
        )
        
        # Term structure favorability (contango vs backwardation)
        favorable_term_structure = indicators.term_structure > 1.05  # Steep structure
        
        # Earnings season bonus
        earnings_boost = indicators.earnings_season
        
        # Score-based approach
        edge_score = 0
        
        if high_vix:
            edge_score += 3
        if market_stress:
            edge_score += 2
        if favorable_term_structure:
            edge_score += 1
        if earnings_boost:
            edge_score += 1
        
        # Regime classification
        if edge_score >= 4:
            return MarketRegime.HIGH_EDGE
        elif edge_score >= 2:
            return MarketRegime.NEUTRAL
        else:
            return MarketRegime.LOW_EDGE
    
    def should_trade_today(self, current_data: MarketData) -> Tuple[bool, str]:
        """
        Determine if conditions are favorable for opening new positions
        
        Returns:
            (should_trade, reason)
        """
        # Add current data to history
        self.add_market_data(current_data)
        
        # Calculate indicators
        indicators = self.calculate_regime_indicators(current_data)
        
        # Classify regime
        regime = self.classify_regime(indicators)
        
        # Decision logic
        if regime == MarketRegime.HIGH_EDGE:
            reasons = []
            if indicators.vix > 25:
                reasons.append(f"High VIX ({indicators.vix:.1f})")
            if indicators.vix_percentile > 70:
                reasons.append(f"VIX at {indicators.vix_percentile:.0f}th percentile")
            if indicators.put_call_ratio > 1.0:
                reasons.append(f"High put/call ratio ({indicators.put_call_ratio:.2f})")
            if indicators.spy_trend == 'DOWN':
                reasons.append("Market in downtrend")
            
            return True, "High edge conditions: " + ", ".join(reasons)
        
        elif regime == MarketRegime.NEUTRAL:
            return True, f"Neutral conditions: VIX {indicators.vix:.1f}, moderate edge available"
        
        else:
            reasons = []
            if indicators.vix < 15:
                reasons.append(f"Low VIX ({indicators.vix:.1f})")
            if indicators.vix_percentile < 30:
                reasons.append(f"VIX at {indicators.vix_percentile:.0f}th percentile")
            if indicators.spy_trend == 'UP' and indicators.spy_rsi > 70:
                reasons.append("Strong uptrend with overbought conditions")
            
            return False, "Low edge conditions: " + ", ".join(reasons)


class VolatilityRegimeDetector:
    """Specialized detector for volatility regimes"""
    
    def __init__(self):
        self.vix_history: List[float] = []
        self.realized_vol_history: List[float] = []
    
    def calculate_realized_volatility(self, prices: List[float], window: int = 20) -> float:
        """Calculate realized volatility from price series"""
        if len(prices) < window + 1:
            return 0.2  # Default 20% vol
        
        returns = np.diff(np.log(prices[-window-1:]))
        realized_vol = np.std(returns) * np.sqrt(252)  # Annualized
        return realized_vol
    
    def get_vol_risk_premium(self, implied_vol: float, realized_vol: float) -> float:
        """Calculate volatility risk premium (IV - RV)"""
        return implied_vol - realized_vol
    
    def is_high_vol_premium_regime(self, implied_vol: float, 
                                  realized_vol: float, threshold: float = 0.05) -> bool:
        """Check if volatility risk premium is elevated"""
        vol_premium = self.get_vol_risk_premium(implied_vol, realized_vol)
        return vol_premium > threshold