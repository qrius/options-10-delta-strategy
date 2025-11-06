"""
Enhanced market regime detection with stricter filtering conditions
"""
import math
import random
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

from data.models import MarketRegime, MarketData


@dataclass
class EnhancedRegimeIndicators:
    """Enhanced market regime indicators with additional filters"""
    vix: float
    vix_ma_20: float
    vix_percentile: float
    vix_spike: bool  # VIX spike detection
    term_structure: float
    put_call_ratio: float
    spy_rsi: float
    spy_trend: str
    spy_volatility: float  # Realized volatility
    market_stress_score: float  # Composite stress indicator
    earnings_season: bool
    vol_risk_premium: float  # IV vs RV premium
    correlation_breakdown: bool  # Cross-asset correlation stress
    
    
class EnhancedMarketRegimeDetector:
    """Enhanced detector with stricter high-edge conditions"""
    
    def __init__(self, lookback_days: int = 252):
        self.lookback_days = lookback_days
        self.vix_history: List[float] = []
        self.spy_history: List[float] = []
        self.timestamps: List[datetime] = []
        
        # Enhanced thresholds
        self.high_edge_vix_threshold = 30.0  # Raised from 25
        self.high_edge_percentile_threshold = 80.0  # Raised from 70
        self.min_vol_risk_premium = 0.08  # Minimum IV-RV premium
        self.min_stress_score = 6.0  # Out of 10
        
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
    
    def detect_vix_spike(self, current_vix: float, lookback: int = 5) -> bool:
        """Detect VIX spike (sharp increase in volatility)"""
        if len(self.vix_history) < lookback:
            return False
        
        recent_vix = self.vix_history[-lookback:]
        avg_recent_vix = sum(recent_vix) / len(recent_vix)
        
        # VIX spike: current VIX > 150% of recent average AND > 25
        spike_threshold = max(25, avg_recent_vix * 1.5)
        return current_vix > spike_threshold
    
    def calculate_spy_realized_volatility(self, window: int = 20) -> float:
        """Calculate SPY realized volatility"""
        if len(self.spy_history) < window + 1:
            return 0.15  # Default 15% vol
        
        prices = self.spy_history[-window-1:]
        returns = []
        for i in range(1, len(prices)):
            ret = math.log(prices[i] / prices[i-1])
            returns.append(ret)
        
        # Calculate standard deviation
        mean_return = sum(returns) / len(returns)
        variance = sum((r - mean_return)**2 for r in returns) / len(returns)
        daily_vol = math.sqrt(variance)
        
        # Annualize
        return daily_vol * math.sqrt(252)
    
    def calculate_volatility_risk_premium(self, implied_vol: float, 
                                        realized_vol: float) -> float:
        """Calculate volatility risk premium (IV - RV)"""
        return implied_vol - realized_vol
    
    def calculate_market_stress_score(self, indicators: Dict) -> float:
        """Calculate composite market stress score (0-10)"""
        score = 0.0
        
        # VIX component (0-3 points)
        if indicators['vix'] > 35:
            score += 3
        elif indicators['vix'] > 25:
            score += 2
        elif indicators['vix'] > 20:
            score += 1
        
        # VIX percentile component (0-2 points)
        if indicators['vix_percentile'] > 90:
            score += 2
        elif indicators['vix_percentile'] > 75:
            score += 1
        
        # Put/call ratio component (0-2 points)
        if indicators['put_call_ratio'] > 1.3:
            score += 2
        elif indicators['put_call_ratio'] > 1.0:
            score += 1
        
        # Market trend component (0-2 points)
        if indicators['spy_trend'] == 'DOWN':
            score += 2
        elif indicators['spy_rsi'] < 30:  # Oversold
            score += 1
        
        # Volatility premium component (0-1 point)
        if indicators.get('vol_risk_premium', 0) > 0.1:
            score += 1
        
        return min(10.0, score)  # Cap at 10
    
    def detect_correlation_breakdown(self) -> bool:
        """Detect cross-asset correlation breakdown (proxy)"""
        # Simplified: look for high VIX with low realized vol
        if len(self.vix_history) < 10:
            return False
        
        current_vix = self.vix_history[-1]
        realized_vol = self.calculate_spy_realized_volatility(10)
        
        # Correlation breakdown: High implied vol but low realized vol
        return current_vix > 25 and realized_vol < 0.12
    
    def calculate_enhanced_regime_indicators(self, current_data: MarketData) -> EnhancedRegimeIndicators:
        """Calculate all enhanced regime indicators"""
        
        # Basic indicators
        vix_ma_20 = sum(self.vix_history[-20:]) / min(20, len(self.vix_history)) if self.vix_history else current_data.vix
        vix_percentile = self.calculate_vix_percentile(current_data.vix)
        vix_spike = self.detect_vix_spike(current_data.vix)
        
        # Volatility metrics
        spy_realized_vol = self.calculate_spy_realized_volatility()
        implied_vol = current_data.vix / 100  # Convert VIX to decimal
        vol_risk_premium = self.calculate_volatility_risk_premium(implied_vol, spy_realized_vol)
        
        # Term structure (enhanced proxy)
        if len(self.vix_history) >= 5:
            recent_vix_trend = (current_data.vix - sum(self.vix_history[-5:]) / 5) / 5
            term_structure = 1.0 + (recent_vix_trend / 10)  # Enhanced proxy
        else:
            term_structure = 1.0
        
        # Put/Call ratio (enhanced calculation)
        base_pc_ratio = 0.8
        vix_adjustment = (current_data.vix - 20) * 0.025  # More sensitive
        market_trend_adjustment = 0.2 if len(self.spy_history) >= 2 and self.spy_history[-1] < self.spy_history[-2] else 0
        put_call_ratio = max(0.5, min(2.5, base_pc_ratio + vix_adjustment + market_trend_adjustment))
        
        # SPY metrics
        spy_rsi = self.calculate_spy_rsi()
        spy_trend = self.detect_spy_trend()
        
        # Enhanced indicators
        correlation_breakdown = self.detect_correlation_breakdown()
        
        # Market stress score
        temp_indicators = {
            'vix': current_data.vix,
            'vix_percentile': vix_percentile,
            'put_call_ratio': put_call_ratio,
            'spy_trend': spy_trend,
            'spy_rsi': spy_rsi,
            'vol_risk_premium': vol_risk_premium
        }
        market_stress_score = self.calculate_market_stress_score(temp_indicators)
        
        # Earnings season
        earnings_season = self.is_earnings_season(current_data.timestamp)
        
        return EnhancedRegimeIndicators(
            vix=current_data.vix,
            vix_ma_20=vix_ma_20,
            vix_percentile=vix_percentile,
            vix_spike=vix_spike,
            term_structure=term_structure,
            put_call_ratio=put_call_ratio,
            spy_rsi=spy_rsi,
            spy_trend=spy_trend,
            spy_volatility=spy_realized_vol,
            market_stress_score=market_stress_score,
            earnings_season=earnings_season,
            vol_risk_premium=vol_risk_premium,
            correlation_breakdown=correlation_breakdown
        )
    
    def classify_enhanced_regime(self, indicators: EnhancedRegimeIndicators) -> MarketRegime:
        """
        Enhanced regime classification with stricter conditions
        
        HIGH-EDGE CONDITIONS (All must be met):
        1. VIX > 30 OR VIX > 80th percentile
        2. Market stress score >= 6/10
        3. Volatility risk premium > 8%
        4. At least one of: VIX spike, earnings season, correlation breakdown
        5. Not in strong uptrend with low volatility
        """
        
        # Primary VIX condition (stricter)
        high_vix_condition = (
            indicators.vix > self.high_edge_vix_threshold or 
            indicators.vix_percentile > self.high_edge_percentile_threshold
        )
        
        # Market stress condition
        high_stress_condition = indicators.market_stress_score >= self.min_stress_score
        
        # Volatility premium condition
        high_vol_premium_condition = indicators.vol_risk_premium > self.min_vol_risk_premium
        
        # Additional catalysts
        catalyst_condition = (
            indicators.vix_spike or
            indicators.earnings_season or
            indicators.correlation_breakdown or
            indicators.put_call_ratio > 1.2
        )
        
        # Avoid strong uptrends with low volatility
        avoid_condition = not (
            indicators.spy_trend == 'UP' and 
            indicators.spy_rsi > 70 and 
            indicators.spy_volatility < 0.12
        )
        
        # HIGH-EDGE: All conditions must be met
        if (high_vix_condition and high_stress_condition and 
            high_vol_premium_condition and catalyst_condition and avoid_condition):
            return MarketRegime.HIGH_EDGE
        
        # NEUTRAL: Some conditions met
        elif (high_vix_condition or high_stress_condition) and avoid_condition:
            return MarketRegime.NEUTRAL
        
        # LOW-EDGE: Poor conditions
        else:
            return MarketRegime.LOW_EDGE
    
    def should_trade_today_enhanced(self, current_data: MarketData) -> Tuple[bool, str]:
        """
        Enhanced trading decision with stricter criteria
        """
        # Add current data to history
        self.add_market_data(current_data)
        
        # Calculate enhanced indicators
        indicators = self.calculate_enhanced_regime_indicators(current_data)
        
        # Classify regime
        regime = self.classify_enhanced_regime(indicators)
        
        # Build detailed reasoning
        reasons = []
        
        if regime == MarketRegime.HIGH_EDGE:
            reasons.append(f"HIGH-EDGE REGIME DETECTED")
            
            if indicators.vix > self.high_edge_vix_threshold:
                reasons.append(f"• VIX extremely elevated: {indicators.vix:.1f}")
            if indicators.vix_percentile > self.high_edge_percentile_threshold:
                reasons.append(f"• VIX at {indicators.vix_percentile:.0f}th percentile")
            if indicators.vix_spike:
                reasons.append(f"• VIX spike detected")
            if indicators.market_stress_score >= self.min_stress_score:
                reasons.append(f"• Market stress score: {indicators.market_stress_score:.1f}/10")
            if indicators.vol_risk_premium > self.min_vol_risk_premium:
                reasons.append(f"• High vol premium: {indicators.vol_risk_premium:.1%}")
            if indicators.put_call_ratio > 1.0:
                reasons.append(f"• Elevated put/call ratio: {indicators.put_call_ratio:.2f}")
            if indicators.earnings_season:
                reasons.append(f"• Earnings season premium expansion")
            if indicators.correlation_breakdown:
                reasons.append(f"• Cross-asset correlation breakdown")
            
            return True, "\n".join(reasons)
        
        elif regime == MarketRegime.NEUTRAL:
            reasons.append(f"NEUTRAL CONDITIONS")
            reasons.append(f"• VIX: {indicators.vix:.1f} (moderate)")
            reasons.append(f"• Stress score: {indicators.market_stress_score:.1f}/10")
            reasons.append(f"• Vol premium: {indicators.vol_risk_premium:.1%}")
            
            # Only trade in neutral if vol premium is decent
            if indicators.vol_risk_premium > 0.05:
                return True, "\n".join(reasons + ["• Sufficient vol premium for selective trading"])
            else:
                return False, "\n".join(reasons + ["• Vol premium too low for trading"])
        
        else:  # LOW_EDGE
            reasons.append(f"LOW-EDGE CONDITIONS - AVOID TRADING")
            
            if indicators.vix < 20:
                reasons.append(f"• Low VIX: {indicators.vix:.1f}")
            if indicators.vix_percentile < 50:
                reasons.append(f"• VIX below median: {indicators.vix_percentile:.0f}th percentile")
            if indicators.market_stress_score < 4:
                reasons.append(f"• Low stress score: {indicators.market_stress_score:.1f}/10")
            if indicators.vol_risk_premium < 0.03:
                reasons.append(f"• Poor vol premium: {indicators.vol_risk_premium:.1%}")
            if indicators.spy_trend == 'UP' and indicators.spy_rsi > 70:
                reasons.append(f"• Strong uptrend with overbought conditions")
            
            return False, "\n".join(reasons)
    
    # Inherit other methods from original detector
    def calculate_vix_percentile(self, current_vix: float) -> float:
        """Calculate VIX percentile over lookback period"""
        if len(self.vix_history) < 30:
            return 50.0
        
        vix_count = sum(1 for vix in self.vix_history if vix <= current_vix)
        return (vix_count / len(self.vix_history)) * 100
    
    def calculate_spy_rsi(self, period: int = 14) -> float:
        """Calculate RSI for SPY"""
        if len(self.spy_history) < period + 1:
            return 50.0
        
        prices = self.spy_history[-period-1:]
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(-change)
        
        avg_gain = sum(gains) / len(gains)
        avg_loss = sum(losses) / len(losses)
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def detect_spy_trend(self, short_ma: int = 20, long_ma: int = 50) -> str:
        """Detect SPY trend using moving averages"""
        if len(self.spy_history) < long_ma:
            return 'SIDEWAYS'
        
        short_ma_val = sum(self.spy_history[-short_ma:]) / short_ma
        long_ma_val = sum(self.spy_history[-long_ma:]) / long_ma
        current_price = self.spy_history[-1]
        
        if current_price > short_ma_val > long_ma_val:
            return 'UP'
        elif current_price < short_ma_val < long_ma_val:
            return 'DOWN'
        else:
            return 'SIDEWAYS'
    
    def is_earnings_season(self, current_date: datetime) -> bool:
        """Determine if we're in earnings season"""
        month = current_date.month
        earnings_months = {1, 2, 4, 5, 7, 8, 10, 11}
        return month in earnings_months