#!/usr/bin/env python3
"""
Debug version of daily stock screener - tests with fewer stocks
"""
import sys
sys.path.append('/Users/ll/Sandbox/Options 10 Delta Strategy')

from src.screener.stock_screener import StockScreener, ScreenerCriteria
from datetime import datetime

def main():
    print("🔍 DEBUG: Stock Screener Starting...")
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Initialize screener
        screener = StockScreener()
        print("✅ Screener initialized")
        
        # Test with just 5 stocks first
        test_symbols = ['AAPL', 'MSFT', 'AMD', 'INTC', 'NVDA']
        print(f"🧪 Testing with {len(test_symbols)} stocks: {test_symbols}")
        
        # Try to screen just these stocks
        for i, symbol in enumerate(test_symbols, 1):
            print(f"📊 [{i}/{len(test_symbols)}] Fetching data for {symbol}...")
            try:
                data = screener.fetch_stock_data(symbol)
                if data:
                    print(f"✅ {symbol}: Price ${data.get('price', 'N/A'):.2f}")
                else:
                    print(f"❌ {symbol}: No data")
            except Exception as e:
                print(f"❌ {symbol}: Error - {str(e)}")
        
        print("\n🎯 Debug test completed!")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()