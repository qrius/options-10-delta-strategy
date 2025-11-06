#!/usr/bin/env python3
"""
Quick Test Screener - Immediate results with 5 stocks
"""
import sys
sys.path.append('/Users/ll/Sandbox/Options 10 Delta Strategy')

from datetime import datetime
import yfinance as yf

def quick_test():
    print("🚀 QUICK STOCK SCREENER TEST")
    print("="*40)
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test with 5 liquid stocks
    test_stocks = ['AAPL', 'MSFT', 'AMD', 'NVDA', 'TSLA']
    
    print(f"\n🔍 Testing {len(test_stocks)} stocks...")
    print(f"{'Symbol':<6} {'Price':<8} {'Volume':<10} {'Status'}")
    print("-"*35)
    
    for symbol in test_stocks:
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            
            if not hist.empty:
                price = hist['Close'].iloc[-1]
                volume = hist['Volume'].iloc[-1]
                status = "✅ OK"
                
                # Simple scoring based on price range for 10-delta strategy
                if 5 <= price <= 50:
                    score = "🎯 GOOD"
                elif price < 5:
                    score = "⬇️ LOW"
                else:
                    score = "⬆️ HIGH"
                    
                print(f"{symbol:<6} ${price:<7.2f} {volume/1000:.0f}K{'':<6} {score}")
            else:
                print(f"{symbol:<6} {'N/A':<8} {'N/A':<10} ❌ No Data")
                
        except Exception as e:
            print(f"{symbol:<6} {'ERROR':<8} {'N/A':<10} ❌ {str(e)[:10]}")
    
    # VIX check
    print("\n📊 Market Conditions:")
    try:
        vix = yf.Ticker("^VIX")
        vix_data = vix.history(period="1d")
        if not vix_data.empty:
            vix_level = vix_data['Close'].iloc[-1]
            if vix_level >= 25:
                regime = f"🔴 HIGH-EDGE (VIX: {vix_level:.1f}) - TRADE TODAY!"
            elif vix_level >= 20:
                regime = f"🟡 NEUTRAL (VIX: {vix_level:.1f}) - Monitor"
            else:
                regime = f"🟢 LOW-EDGE (VIX: {vix_level:.1f}) - Wait"
            print(f"   {regime}")
    except:
        print("   ❓ VIX data unavailable")
    
    print(f"\n✅ Quick test completed!")
    print(f"💡 For full screening, use: python fast_daily_screener.py")

if __name__ == "__main__":
    quick_test()