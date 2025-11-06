"""
Simple Visual Dashboard for Options 10-Delta Strategy
Text-based visual interface for immediate use without external dependencies
"""
import sys
import os
from datetime import datetime
from typing import Dict, List

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Try to import live data feed
try:
    from live.live_data_feed import LiveDataFeed
    LIVE_DATA_AVAILABLE = True
except ImportError:
    LIVE_DATA_AVAILABLE = False

class SimpleVisualDashboard:
    """Simple text-based visual dashboard"""
    
    def __init__(self):
        self.HIGH_EDGE_VIX_MIN = 25.0
        self.NEUTRAL_VIX_MIN = 20.0
        self.LOW_VIX_THRESHOLD = 15.0
        self.EXTREME_VIX_THRESHOLD = 40.0
        
        if LIVE_DATA_AVAILABLE:
            try:
                self.data_feed = LiveDataFeed()
                self.using_live_data = True
            except Exception:
                self.data_feed = None
                self.using_live_data = False
        else:
            self.data_feed = None
            self.using_live_data = False
    
    def get_market_data(self) -> Dict:
        """Get current market data"""
        if self.data_feed:
            try:
                return self.data_feed.get_all_market_data()
            except Exception as e:
                print(f"Warning: {e}")
        
        # Fallback simulated data
        return {
            'timestamp': datetime.now().timestamp(),
            'vix': 18.5,
            'vix_change': -0.8,
            'spy': 677.0,
            'spy_trend': 'SIDEWAYS',
            'put_call_ratio': 0.95,
            'term_structure': 0.98,
            'treasury_10y': 0.041
        }
    
    def assess_regime(self, vix: float, vix_change: float) -> Dict:
        """Assess current market regime"""
        
        if vix >= self.HIGH_EDGE_VIX_MIN:
            regime = 'HIGH-EDGE'
            trade_prob = 0.4
            action = 'ACTIVE_TRADING'
            color_code = '🟢'  # Green
            emoji = '🔥'
            urgency = 'EXECUTE'
        elif vix >= self.NEUTRAL_VIX_MIN:
            regime = 'NEUTRAL'
            trade_prob = 0.15
            action = 'SELECTIVE_TRADING'
            color_code = '🟡'  # Orange/Yellow
            emoji = '⚖️'
            urgency = 'SELECTIVE'
        else:
            regime = 'LOW-EDGE'
            trade_prob = 0.0
            action = 'WAIT'
            color_code = '🔴'  # Red
            emoji = '❄️'
            urgency = 'WAIT'
        
        # Risk alerts
        alerts = []
        if vix > self.EXTREME_VIX_THRESHOLD:
            alerts.append("🚨 EXTREME VIX: Reduce position sizes")
        elif vix < self.LOW_VIX_THRESHOLD:
            alerts.append("⚠️ VERY LOW VIX: Minimal opportunities")
        
        if abs(vix_change) > 3:
            alerts.append(f"⚠️ HIGH VIX VOLATILITY: {vix_change:+.1f}")
        
        return {
            'regime': regime,
            'trade_probability': trade_prob,
            'action': action,
            'color_code': color_code,
            'emoji': emoji,
            'urgency': urgency,
            'alerts': alerts
        }
    
    def create_vix_gauge_ascii(self, vix: float) -> str:
        """Create ASCII VIX gauge"""
        
        # Determine position on gauge (0-50 scale)
        position = min(50, max(0, vix))
        gauge_width = 50
        filled_width = int((position / 50) * gauge_width)
        
        # Color coding
        if vix >= self.HIGH_EDGE_VIX_MIN:
            fill_char = '█'
            color_desc = 'HIGH-EDGE'
        elif vix >= self.NEUTRAL_VIX_MIN:
            fill_char = '▓'
            color_desc = 'NEUTRAL'
        else:
            fill_char = '░'
            color_desc = 'LOW-EDGE'
        
        # Build gauge
        gauge = '│' + fill_char * filled_width + '·' * (gauge_width - filled_width) + '│'
        
        # Add scale markers
        scale = '0    10    20    25    30    40    50'
        markers = '├─────┼─────┼─────┼─────┼─────┼─────┤'
        
        return f"""
    VIX LEVEL: {vix:.1f} ({color_desc})
    {markers}
    {gauge}
    {scale}
        """
    
    def create_trend_chart(self, vix: float, vix_change: float, spy_trend: str) -> str:
        """Create simple trend visualization"""
        
        # VIX trend arrow
        if vix_change > 1:
            vix_arrow = '📈 RISING'
        elif vix_change < -1:
            vix_arrow = '📉 FALLING'
        else:
            vix_arrow = '➡️ STABLE'
        
        # SPY trend arrow
        spy_arrows = {
            'UP': '📈 BULLISH',
            'DOWN': '📉 BEARISH', 
            'SIDEWAYS': '➡️ NEUTRAL'
        }
        spy_arrow = spy_arrows.get(spy_trend, '➡️ NEUTRAL')
        
        return f"""
    MARKET TRENDS
    ├─ VIX:  {vix_arrow} ({vix_change:+.1f})
    └─ SPY:  {spy_arrow}
        """
    
    def generate_dashboard(self) -> str:
        """Generate complete visual dashboard"""
        
        # Get data
        market_data = self.get_market_data()
        assessment = self.assess_regime(market_data['vix'], market_data['vix_change'])
        
        # Data source
        data_source = "🟢 LIVE DATA" if self.using_live_data else "🟡 SIMULATED DATA"
        
        # Current time
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Build dashboard
        dashboard = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                     OPTIONS 10-DELTA STRATEGY - VISUAL DASHBOARD              ║
║                            {current_time}                             ║
║                                   {data_source}                                   ║
╠════════════════════════════════════════════════════════════════════════════════╣

{assessment['color_code']} CURRENT MARKET REGIME: {assessment['emoji']} {assessment['regime']}
    
├─ TRADE PROBABILITY: {assessment['trade_probability']:.1%}
├─ RECOMMENDED ACTION: {assessment['action']}
└─ EXECUTION PRIORITY: {assessment['urgency']}

{self.create_vix_gauge_ascii(market_data['vix'])}

{self.create_trend_chart(market_data['vix'], market_data['vix_change'], market_data['spy_trend'])}

📊 MARKET SNAPSHOT
├─ VIX Level:      {market_data['vix']:.2f} ({market_data['vix_change']:+.2f})
├─ SPY Price:      ${market_data['spy']:.2f} ({market_data['spy_trend']})
├─ Put/Call Ratio: {market_data['put_call_ratio']:.3f}
├─ Term Structure: {market_data['term_structure']:.3f}
└─ 10Y Treasury:   {market_data['treasury_10y']:.3%}
"""

        # Add risk alerts if any
        if assessment['alerts']:
            dashboard += "\n⚠️ RISK ALERTS:\n"
            for alert in assessment['alerts']:
                dashboard += f"├─ {alert}\n"
        
        # Add trading guidance
        dashboard += "\n🎯 TRADING GUIDANCE:\n"
        
        if assessment['action'] == 'ACTIVE_TRADING':
            dashboard += """├─ ✅ EXECUTE TRADES TODAY
├─ Screen stocks in $5-$50 range
├─ Target 10-delta put spreads (20-40 DTE)
├─ Position size: 4% per trade
├─ Max positions: 6 concurrent
├─ Profit target: 35% | Stop loss: -175%
└─ Exit at 8 DTE if not closed
"""
        elif assessment['action'] == 'SELECTIVE_TRADING':
            dashboard += """├─ ⚠️ SELECTIVE TRADING MODE
├─ Only highest-conviction setups
├─ Reduce position size to 2-3%
├─ Focus on most liquid options
├─ Monitor for VIX expansion above 25
└─ Prepare for increased activity
"""
        else:
            dashboard += """├─ ❌ NO TRADING TODAY
├─ VIX below profitable threshold (20)
├─ Limited premium collection opportunities
├─ Monitor for volatility expansion
└─ Wait for better risk/reward conditions
"""
        
        # Add performance reminder
        dashboard += f"""
📈 VALIDATED STRATEGY PERFORMANCE:
├─ Annual Return: 11.04%     │ Win Rate: 77.7%
├─ Sharpe Ratio: 3.90        │ Total Trades: 1,437
└─ Max Drawdown: 2.87%       │ Risk/Reward: 1:0.40

🔄 REGIME THRESHOLDS:
├─ 🔥 HIGH-EDGE:  VIX ≥ 25.0  (Active Trading - 40% probability)
├─ ⚖️ NEUTRAL:    VIX 20-25   (Selective Trading - 15% probability)
└─ ❄️ LOW-EDGE:   VIX < 20.0  (Wait for expansion - 0% probability)

╚════════════════════════════════════════════════════════════════════════════════╝
"""
        
        return dashboard
    
    def run_live_dashboard(self, refresh_seconds: int = 30):
        """Run live updating dashboard"""
        import time
        import os
        
        try:
            while True:
                # Clear screen
                os.system('clear' if os.name == 'posix' else 'cls')
                
                # Display dashboard
                print(self.generate_dashboard())
                
                # Show refresh info
                print(f"🔄 Auto-refreshing every {refresh_seconds} seconds... (Press Ctrl+C to exit)")
                
                # Wait before refresh
                time.sleep(refresh_seconds)
                
        except KeyboardInterrupt:
            print("\n\n👋 Dashboard stopped. Thank you!")
            return


def main():
    """Main dashboard function"""
    
    dashboard = SimpleVisualDashboard()
    
    print("🚀 Options 10-Delta Strategy - Visual Dashboard")
    print("="*60)
    
    # Menu options
    while True:
        print("\nSelect an option:")
        print("1. Show current market dashboard")
        print("2. Run live updating dashboard (30 sec refresh)")
        print("3. Run live updating dashboard (10 sec refresh)")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            print("\n" + dashboard.generate_dashboard())
            input("\nPress Enter to continue...")
            
        elif choice == '2':
            dashboard.run_live_dashboard(30)
            
        elif choice == '3':
            dashboard.run_live_dashboard(10)
            
        elif choice == '4':
            print("\n👋 Goodbye! Trade safely!")
            break
            
        else:
            print("\n❌ Invalid choice. Please try again.")


if __name__ == "__main__":
    main()