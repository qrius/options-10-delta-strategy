#!/usr/bin/env python3
"""
Live Market Assessment Tool
Command-line interface for real-time market condition analysis
"""
import argparse
import sys
import os
from datetime import datetime

# Add src to path
src_path = os.path.join(os.path.dirname(__file__), 'src')
sys.path.insert(0, src_path)

# Now we can import directly from the live module
from live.market_monitor import LiveMarketMonitor


def get_current_market_data():
    """
    Get current market data (placeholder for live data feed)
    In production, this would connect to real market data APIs
    """
    
    # For demo purposes, provide realistic current market simulation
    # In production, integrate with:
    # - Yahoo Finance API
    # - Alpha Vantage
    # - Interactive Brokers API
    # - Bloomberg Terminal
    
    print("📡 Fetching current market data...")
    print("   (In production: connects to live data feeds)")
    
    # Simulate current market conditions
    current_vix = 26.8     # Moderate volatility
    current_spy = 4547.2   # Current SPY price
    put_call_ratio = 1.15  # Slight fear
    term_structure = 0.92  # Slight backwardation
    
    print(f"   ✓ VIX: {current_vix}")
    print(f"   ✓ SPY: ${current_spy}")
    print(f"   ✓ P/C Ratio: {put_call_ratio}")
    print(f"   ✓ Term Structure: {term_structure}")
    
    return current_vix, current_spy, put_call_ratio, term_structure


def main():
    """Main command-line interface"""
    
    parser = argparse.ArgumentParser(
        description='Options 10-Delta Strategy - Live Market Assessment',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python live_assessment.py                    # Use current market data
  python live_assessment.py --vix 32.5 --spy 4400   # Manual input
  python live_assessment.py --watch           # Continuous monitoring (future)
        """
    )
    
    parser.add_argument('--vix', type=float, help='Current VIX level')
    parser.add_argument('--spy', type=float, help='Current SPY price')
    parser.add_argument('--put-call-ratio', type=float, default=1.1, 
                       help='Current put/call ratio (default: 1.1)')
    parser.add_argument('--term-structure', type=float, default=0.95,
                       help='VIX term structure ratio (default: 0.95)')
    parser.add_argument('--watch', action='store_true',
                       help='Continuous monitoring mode (future feature)')
    parser.add_argument('--quiet', action='store_true',
                       help='Suppress data fetching messages')
    
    args = parser.parse_args()
    
    try:
        # Initialize monitor
        if not args.quiet:
            print("🚀 Initializing Options 10-Delta Strategy Market Monitor...")
            print("   Based on validated strategy: 11.04% annual return, 3.90 Sharpe ratio")
        
        monitor = LiveMarketMonitor()
        
        # Get market data
        if args.vix and args.spy:
            # Use provided data
            current_vix = args.vix
            current_spy = args.spy
            put_call_ratio = args.put_call_ratio
            term_structure = args.term_structure
            
            if not args.quiet:
                print(f"📊 Using provided market data:")
                print(f"   VIX: {current_vix}, SPY: ${current_spy}")
        else:
            # Fetch current data
            current_vix, current_spy, put_call_ratio, term_structure = get_current_market_data()
        
        # Generate assessment
        if not args.quiet:
            print("\\n🔍 Analyzing market conditions...")
        
        report = monitor.generate_daily_report(current_vix, current_spy)
        print("\\n" + report)
        
        # Additional quick summary
        assessment = monitor.assess_current_market(current_vix, current_spy, 
                                                 put_call_ratio, term_structure)
        
        print("\\n" + "="*80)
        print("🎯 QUICK DECISION SUMMARY")
        print("="*80)
        print(f"Edge Quality: {assessment.edge_quality}")
        print(f"Action: {assessment.recommended_action}")
        print(f"Trade Today: {'YES' if assessment.trade_probability > 0 else 'NO'} ({assessment.trade_probability:.1%} probability)")
        
        if assessment.recommended_action == 'ACTIVE_TRADING':
            print("\\n💡 SUGGESTED NEXT STEPS:")
            print("1. Screen stocks in $5-$50 range with good liquidity")
            print("2. Look for 10-delta put spreads with 20-40 DTE")
            print("3. Target 35% profit, -175% stop loss")
            print("4. Position size: 4% of portfolio per trade")
            print("5. Maximum 6 concurrent positions")
        elif assessment.recommended_action == 'SELECTIVE_TRADING':
            print("\\n💡 SUGGESTED NEXT STEPS:")
            print("1. Only take highest-conviction setups")
            print("2. Consider smaller position sizes (2-3%)")
            print("3. Focus on most liquid underlyings")
        else:
            print("\\n💡 SUGGESTED NEXT STEPS:")
            print("1. Wait for VIX to rise above 20")
            print("2. Monitor for volatility expansion catalysts")
            print("3. Prepare watchlist for when conditions improve")
        
        if args.watch:
            print("\\n⏰ Continuous monitoring mode not yet implemented")
            print("   Future enhancement: real-time data feeds + alerts")
        
        return 0
        
    except KeyboardInterrupt:
        print("\\n\\n👋 Monitoring interrupted by user")
        return 0
    except Exception as e:
        print(f"\\n❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())