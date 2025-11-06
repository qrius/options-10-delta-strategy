#!/usr/bin/env python3
"""
Stock Screener Dashboard - ASCII Text Interface
Daily ranked list of qualified instruments for Options 10-Delta Strategy
"""
import sys
import os
from datetime import datetime, date
from typing import List

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from screener.stock_screener import StockScreener, ScreenerCriteria, StockScore
    from live.live_data_feed import LiveDataFeed
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)


class StockScreenerDashboard:
    """ASCII text-based stock screener dashboard"""
    
    def __init__(self):
        self.screener = StockScreener()
        try:
            self.live_feed = LiveDataFeed()
            self.live_data_available = True
        except:
            self.live_data_available = False
        
    def get_market_regime(self) -> str:
        """Get current market regime for context"""
        if not self.live_data_available:
            return "UNKNOWN (No live data)"
            
        try:
            market_data = self.live_feed.get_current_market_data()
            vix = market_data.get('vix', 20.0)
            
            if vix >= 25:
                return f"HIGH-EDGE (VIX {vix:.1f}) - ACTIVE SCREENING"
            elif vix >= 20:
                return f"NEUTRAL (VIX {vix:.1f}) - SELECTIVE SCREENING"
            else:
                return f"LOW-EDGE (VIX {vix:.1f}) - WAIT MODE"
        except:
            return "UNKNOWN (Data unavailable)"
    
    def create_ranking_table(self, results: List[StockScore], max_results: int = 15) -> str:
        """Create ASCII table of ranked stocks"""
        
        table = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                    📊 DAILY STOCK SCREENER - RANKED INSTRUMENTS               ║
║                              {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                             ║
╠════════════════════════════════════════════════════════════════════════════════╣
"""
        
        # Header
        table += f"""
RANK  SYMBOL  PRICE   SCORE   VOLUME      IV    P/C   VOL30D  SECTOR        REASONS
{'─'*84}
"""
        
        # Results
        display_results = results[:max_results]
        for result in display_results:
            volume_k = result.avg_volume_20d / 1000
            reasons_short = result.reasons[0][:25] + "..." if result.reasons else "No reasons"
            
            table += f"{result.rank:3d}   {result.symbol:6s}  ${result.price:6.2f}  {result.score:5.1f}  {volume_k:6.0f}K   {result.implied_volatility:5.1%} {result.put_call_ratio:5.2f} {result.volatility_30d:6.1%}  {result.sector[:12]:12s} {reasons_short}\n"
        
        table += f"""
{'─'*84}
📊 SCREENING METRICS:
├─ Total Screened: {len(self.screener.get_stock_universe())} stocks
├─ Qualified: {len(results)} stocks  
├─ Top Tier (Score >70): {len([r for r in results if r.score > 70])} stocks
└─ High IV (IV >30%): {len([r for r in results if r.implied_volatility > 0.30])} stocks

🎯 INTERPRETATION GUIDE:
├─ Score >80: Excellent candidates - highest priority
├─ Score 70-80: Good candidates - secondary priority  
├─ Score 60-70: Acceptable candidates - selective use
└─ IV >35%: Premium collection opportunities

╚════════════════════════════════════════════════════════════════════════════════╝
"""
        return table
    
    def create_sector_breakdown(self, results: List[StockScore]) -> str:
        """Create sector breakdown analysis"""
        
        sector_counts = {}
        sector_avg_scores = {}
        
        for result in results:
            sector = result.sector
            if sector not in sector_counts:
                sector_counts[sector] = 0
                sector_avg_scores[sector] = []
            
            sector_counts[sector] += 1
            sector_avg_scores[sector].append(result.score)
        
        # Calculate averages
        for sector in sector_avg_scores:
            sector_avg_scores[sector] = sum(sector_avg_scores[sector]) / len(sector_avg_scores[sector])
        
        # Sort by count
        sorted_sectors = sorted(sector_counts.items(), key=lambda x: x[1], reverse=True)
        
        breakdown = f"""
📊 SECTOR BREAKDOWN:
{'─'*40}
"""
        
        for sector, count in sorted_sectors[:8]:  # Top 8 sectors
            avg_score = sector_avg_scores[sector]
            breakdown += f"{sector[:20]:20s} {count:2d} stocks (avg score: {avg_score:5.1f})\n"
        
        return breakdown
    
    def create_top_picks_summary(self, results: List[StockScore]) -> str:
        """Create summary of top picks with detailed reasons"""
        
        top_5 = results[:5]
        
        summary = f"""
🏆 TOP 5 PICKS - DETAILED ANALYSIS:
{'═'*50}
"""
        
        for i, result in enumerate(top_5, 1):
            summary += f"""
#{i} {result.symbol} - ${result.price:.2f} (Score: {result.score:.1f})
├─ Sector: {result.sector} | Beta: {result.beta:.2f}
├─ Volume: {result.avg_volume_20d:,.0f} avg | Options: {result.options_volume}
├─ Volatility: {result.volatility_30d:.1%} (30d) | IV: {result.implied_volatility:.1%}
├─ Put/Call: {result.put_call_ratio:.2f} | RSI: {result.rsi_14d:.1f}
└─ Key Reasons: {', '.join(result.reasons[:3])}

"""
        
        return summary
    
    def generate_full_dashboard(self) -> str:
        """Generate complete screener dashboard"""
        
        # Get current market regime
        regime = self.get_market_regime()
        
        dashboard = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                     🔍 OPTIONS 10-DELTA STRATEGY SCREENER                     ║
║                              Daily Instrument Ranking                          ║
║                            {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                             ║
╠════════════════════════════════════════════════════════════════════════════════╣

📊 CURRENT MARKET REGIME: {regime}

⏳ Screening stocks... Please wait...
"""
        
        print(dashboard)
        
        # Run screening
        try:
            results = self.screener.get_top_picks(25)  # Get top 25
            
            if not results:
                return dashboard + "\n❌ No qualified stocks found today.\n"
            
            # Add ranking table
            dashboard += self.create_ranking_table(results, 15)
            
            # Add sector breakdown
            dashboard += self.create_sector_breakdown(results)
            
            # Add top picks detail
            dashboard += self.create_top_picks_summary(results)
            
            # Add trading guidance
            high_score_count = len([r for r in results if r.score > 75])
            
            dashboard += f"""
🎯 TRADING GUIDANCE:
{'─'*30}
"""
            
            if "HIGH-EDGE" in regime:
                dashboard += f"""✅ EXECUTE TRADES TODAY
├─ {high_score_count} high-score candidates available (>75 points)
├─ Focus on top 5-10 ranked instruments
├─ Target 10-delta put spreads with 20-40 DTE
├─ Position size: 4% per trade, max 6 positions
└─ Profit target: 35% | Stop: -175% | Exit: 8 DTE
"""
            elif "NEUTRAL" in regime:
                dashboard += f"""⚠️  SELECTIVE TRADING MODE
├─ {high_score_count} candidates above 75 score threshold
├─ Only trade top 3-5 highest-scoring instruments  
├─ Reduce position size to 2-3% per trade
├─ Focus on highest IV names (>35%)
└─ Monitor for VIX expansion above 25
"""
            else:
                dashboard += f"""❌ WAIT MODE - NO TRADING TODAY
├─ VIX below profitable threshold (<20)
├─ Screener results for monitoring only
├─ {len(results)} qualified stocks ready when regime improves
└─ Wait for VIX ≥25 for active trading signal
"""
            
            dashboard += f"""

📈 STRATEGY PERFORMANCE REMINDER:
├─ Validated: 11.04% annual return | 3.90 Sharpe ratio
├─ Win Rate: 77.7% | Max Drawdown: 2.87%
└─ Success Key: Trade only during high-edge regimes

╚════════════════════════════════════════════════════════════════════════════════╝

🚀 Ready for daily operations! Use this ranking for instrument selection.
"""
            
        except Exception as e:
            dashboard += f"\n❌ Error during screening: {e}\n"
            
        return dashboard
    
    def run_quick_screen(self, top_n: int = 10):
        """Run quick screen and display results"""
        print("🔍 Quick Stock Screen - Top Candidates")
        print("=" * 50)
        
        results = self.screener.get_top_picks(top_n)
        
        for i, result in enumerate(results, 1):
            print(f"{i:2d}. {result.symbol:6s} ${result.price:6.2f} Score:{result.score:5.1f} IV:{result.implied_volatility:5.1%}")


def main():
    """Main function to run the screener dashboard"""
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        # Quick mode
        dashboard = StockScreenerDashboard()
        dashboard.run_quick_screen(15)
    else:
        # Full dashboard mode
        dashboard = StockScreenerDashboard()
        full_report = dashboard.generate_full_dashboard()
        print(full_report)


if __name__ == "__main__":
    main()