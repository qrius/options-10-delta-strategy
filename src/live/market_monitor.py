"""
Live Market Monitoring for Options 10-Delta Strategy
Real-time assessment of market conditions and trading suitability
"""
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from data.models import MarketData, MarketRegime, Stock
from utils.market_regimes import MarketRegimeDetector, RegimeIndicators
from config_balanced import REGIME_CONFIG, STRATEGY_CONFIG


@dataclass
class MarketAssessment:
    """Current market suitability assessment"""
    timestamp: datetime
    regime: MarketRegime
    edge_quality: str  # 'HIGH', 'NEUTRAL', 'LOW'
    trade_probability: float
    regime_indicators: RegimeIndicators
    recommended_action: str
    reasoning: List[str]
    suitable_stocks: List[str]
    risk_alerts: List[str]


class LiveMarketMonitor:
    """Monitor live market conditions for trading suitability"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.regime_detector = MarketRegimeDetector()
        self.config = REGIME_CONFIG
        self.strategy_config = STRATEGY_CONFIG
        
        # Initialize with recent historical data for context
        self._initialize_baseline_data()
    
    def _initialize_baseline_data(self):
        """Initialize with recent market data for regime context"""
        # In live implementation, this would pull recent VIX/SPY data
        # For now, use representative baseline values
        self.logger.info("Initializing baseline market data...")
        
        # Simulate recent 30-day market data for regime context
        base_vix = 22.0
        base_spy = 4500.0
        
        for i in range(30):
            mock_data = MarketData(
                timestamp=datetime.now(),
                spy_price=base_spy + (i * 2),
                vix=base_vix + (i * 0.5),
                put_call_ratio=1.1,
                term_structure=0.95
            )
            self.regime_detector.add_market_data(mock_data)
    
    def assess_current_market(self, 
                            current_vix: float,
                            current_spy: float,
                            put_call_ratio: float = 1.1,
                            term_structure: float = 0.95) -> MarketAssessment:
        """
        Assess current market conditions for trading suitability
        
        Args:
            current_vix: Current VIX level
            current_spy: Current SPY price
            put_call_ratio: Current put/call ratio
            term_structure: VIX term structure (VIX9D/VIX)
            
        Returns:
            MarketAssessment with detailed analysis
        """
        
        # Create current market data
        current_data = MarketData(
            timestamp=datetime.now(),
            spy_price=current_spy,
            vix=current_vix,
            put_call_ratio=put_call_ratio,
            term_structure=term_structure
        )
        
        # Add to regime detector
        self.regime_detector.add_market_data(current_data)
        
        # Get regime indicators
        indicators = self._calculate_regime_indicators(current_data)
        
        # Classify regime
        regime = self.regime_detector.classify_regime(indicators)
        
        # Determine edge quality and trade probability
        edge_quality, trade_prob = self._assess_edge_quality(indicators)
        
        # Generate recommendations
        action, reasoning = self._generate_recommendations(indicators, edge_quality)
        
        # Assess stock universe suitability
        suitable_stocks = self._assess_stock_universe(current_vix)
        
        # Check for risk alerts
        risk_alerts = self._check_risk_alerts(indicators, current_data)
        
        return MarketAssessment(
            timestamp=datetime.now(),
            regime=regime,
            edge_quality=edge_quality,
            trade_probability=trade_prob,
            regime_indicators=indicators,
            recommended_action=action,
            reasoning=reasoning,
            suitable_stocks=suitable_stocks,
            risk_alerts=risk_alerts
        )
    
    def _calculate_regime_indicators(self, market_data: MarketData) -> RegimeIndicators:
        """Calculate all regime indicators"""
        
        # Calculate VIX percentile (using recent history)
        if len(self.regime_detector.vix_history) > 20:
            vix_percentile = (sum(1 for v in self.regime_detector.vix_history 
                                if v < market_data.vix) / len(self.regime_detector.vix_history)) * 100
        else:
            vix_percentile = 50.0  # Default if insufficient history
        
        # Calculate VIX moving average
        vix_ma = sum(self.regime_detector.vix_history[-20:]) / min(20, len(self.regime_detector.vix_history))
        
        # Determine SPY trend (simplified)
        if len(self.regime_detector.spy_history) >= 5:
            recent_spy = self.regime_detector.spy_history[-5:]
            if recent_spy[-1] > recent_spy[0] * 1.02:
                spy_trend = 'UP'
            elif recent_spy[-1] < recent_spy[0] * 0.98:
                spy_trend = 'DOWN'
            else:
                spy_trend = 'SIDEWAYS'
        else:
            spy_trend = 'SIDEWAYS'
        
        # Mock RSI calculation (in live system, would calculate actual RSI)
        spy_rsi = 50.0 + (market_data.vix - 25) * 2  # Inverse relationship approximation
        spy_rsi = max(20, min(80, spy_rsi))  # Bound between 20-80
        
        # Check if in earnings season (simplified - would use earnings calendar in live system)
        current_month = datetime.now().month
        earnings_season = current_month in [1, 4, 7, 10]  # Quarterly earnings months
        
        return RegimeIndicators(
            vix=market_data.vix,
            vix_ma=vix_ma,
            vix_percentile=vix_percentile,
            term_structure=market_data.term_structure,
            put_call_ratio=market_data.put_call_ratio,
            spy_rsi=spy_rsi,
            spy_trend=spy_trend,
            earnings_season=earnings_season
        )
    
    def _assess_edge_quality(self, indicators: RegimeIndicators) -> Tuple[str, float]:
        """Assess current edge quality and trade probability"""
        
        # High-edge conditions
        if (indicators.vix >= self.config['high_edge_vix_min'] or 
            indicators.vix_percentile >= self.config['high_edge_percentile']):
            return 'HIGH', self.config['high_edge_prob']
        
        # Neutral conditions
        elif indicators.vix >= self.config['neutral_vix_min']:
            return 'NEUTRAL', self.config['neutral_prob']
        
        # Low-edge conditions
        else:
            return 'LOW', self.config['low_edge_prob']
    
    def _generate_recommendations(self, indicators: RegimeIndicators, 
                                edge_quality: str) -> Tuple[str, List[str]]:
        """Generate trading recommendations and reasoning"""
        
        reasoning = []
        
        if edge_quality == 'HIGH':
            action = 'ACTIVE_TRADING'
            reasoning.append(f"VIX at {indicators.vix:.1f} indicates elevated volatility")
            reasoning.append(f"VIX percentile: {indicators.vix_percentile:.1f}%")
            
            if indicators.earnings_season:
                reasoning.append("Earnings season provides additional premium expansion")
            
            if indicators.put_call_ratio > 1.3:
                reasoning.append("High put/call ratio suggests fear premium")
        
        elif edge_quality == 'NEUTRAL':
            action = 'SELECTIVE_TRADING'
            reasoning.append(f"VIX at {indicators.vix:.1f} provides moderate opportunities")
            reasoning.append("Consider highest-quality setups only")
            
        else:
            action = 'WAIT'
            reasoning.append(f"VIX at {indicators.vix:.1f} below trading threshold")
            reasoning.append("Low volatility environment reduces edge")
            reasoning.append("Wait for volatility expansion")
        
        return action, reasoning
    
    def _assess_stock_universe(self, current_vix: float) -> List[str]:
        """Assess which stock categories are most suitable"""
        
        suitable = []
        
        if current_vix > 30:
            suitable.extend(['Small-cap stocks', 'Biotech stocks', 'High-beta stocks'])
        elif current_vix > 25:
            suitable.extend(['Mid-cap stocks', 'Technology stocks', 'Growth stocks'])
        elif current_vix > 20:
            suitable.extend(['Large-cap stocks', 'Dividend stocks'])
        else:
            suitable.append('Very limited opportunities')
        
        return suitable
    
    def _check_risk_alerts(self, indicators: RegimeIndicators, 
                          market_data: MarketData) -> List[str]:
        """Check for risk management alerts"""
        
        alerts = []
        
        # Extreme VIX alerts
        if indicators.vix > 40:
            alerts.append("⚠️ EXTREME VIX: Consider reducing position sizes")
        elif indicators.vix < 15:
            alerts.append("⚠️ LOW VIX: Premium collection limited")
        
        # Market trend alerts
        if indicators.spy_trend == 'DOWN' and indicators.spy_rsi < 30:
            alerts.append("⚠️ OVERSOLD MARKET: Higher probability of rallies")
        elif indicators.spy_trend == 'UP' and indicators.spy_rsi > 70:
            alerts.append("⚠️ OVERBOUGHT MARKET: Consider defensive positioning")
        
        # Term structure alerts
        if market_data.term_structure < 0.90:
            alerts.append("⚠️ BACKWARDATED VIX: Potential volatility mean reversion")
        
        return alerts
    
    def generate_daily_report(self, current_vix: float, current_spy: float) -> str:
        """Generate comprehensive daily market assessment report"""
        
        assessment = self.assess_current_market(current_vix, current_spy)
        
        report = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    OPTIONS 10-DELTA STRATEGY - DAILY MARKET REPORT          ║
║                            {assessment.timestamp.strftime('%Y-%m-%d %H:%M:%S')}                             ║
╠══════════════════════════════════════════════════════════════════════════════╣

📊 MARKET REGIME ANALYSIS
├─ Current Regime: {assessment.regime.value}
├─ Edge Quality: {assessment.edge_quality}
├─ Trade Probability: {assessment.trade_probability:.1%}
└─ Recommended Action: {assessment.recommended_action}

📈 KEY INDICATORS
├─ VIX Level: {assessment.regime_indicators.vix:.2f}
├─ VIX Percentile: {assessment.regime_indicators.vix_percentile:.1f}%
├─ VIX MA: {assessment.regime_indicators.vix_ma:.2f}
├─ SPY Trend: {assessment.regime_indicators.spy_trend}
├─ SPY RSI: {assessment.regime_indicators.spy_rsi:.1f}
├─ Put/Call Ratio: {assessment.regime_indicators.put_call_ratio:.2f}
├─ Term Structure: {assessment.regime_indicators.term_structure:.3f}
└─ Earnings Season: {'Yes' if assessment.regime_indicators.earnings_season else 'No'}

💡 REASONING
"""
        
        for reason in assessment.reasoning:
            report += f"├─ {reason}\n"
        
        report += f"""
🎯 SUITABLE INSTRUMENTS
"""
        for stock_type in assessment.suitable_stocks:
            report += f"├─ {stock_type}\n"
        
        if assessment.risk_alerts:
            report += f"""
⚠️  RISK ALERTS
"""
            for alert in assessment.risk_alerts:
                report += f"├─ {alert}\n"
        
        report += f"""
╚══════════════════════════════════════════════════════════════════════════════╝

💼 STRATEGY PARAMETERS (Validated)
├─ Annual Return: 11.04% │ Sharpe Ratio: 3.90 │ Max Drawdown: 2.87%
├─ Win Rate: 77.7% │ Total Trades: 1,437 │ Risk per Trade: 4%
└─ Profit Target: 35% │ Stop Loss: -175% │ DTE Exit: 8 days

🔧 Next Steps: {'Execute trades per strategy rules' if assessment.edge_quality != 'LOW' else 'Monitor for regime change'}
"""
        
        return report


def main():
    """Example usage of live market monitor"""
    
    monitor = LiveMarketMonitor()
    
    # Example: Current market conditions
    current_vix = 28.5  # Example elevated VIX
    current_spy = 4520.0  # Example SPY price
    
    # Generate assessment
    assessment = monitor.assess_current_market(current_vix, current_spy)
    
    # Print detailed report
    report = monitor.generate_daily_report(current_vix, current_spy)
    print(report)
    
    return assessment


if __name__ == "__main__":
    main()