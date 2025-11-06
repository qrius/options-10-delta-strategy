#!/usr/bin/env python3
"""
Fast Daily Stock Screener - Optimized version
Shows top qualifying stocks for Options 10-Delta Strategy
"""
import sys
sys.path.append('/Users/ll/Sandbox/Options 10 Delta Strategy')

from src.screener.stock_screener import StockScreener, ScreenerCriteria
from datetime import datetime
import concurrent.futures
import time

class FastStockScreenerDashboard:
    def __init__(self):
        self.screener = StockScreener()
        
    def fetch_with_timeout(self, symbol: str, timeout: int = 10) -> tuple:
        """Fetch stock data with timeout"""
        try:
            start_time = time.time()
            data = self.screener.fetch_stock_data(symbol)
            elapsed = time.time() - start_time
            return symbol, data, elapsed
        except Exception as e:
            return symbol, None, 0
    
    def screen_top_stocks(self, limit: int = 10) -> list:
        """Screen stocks with parallel processing and timeouts"""
        print("🔍 Scanning stock universe...")
        
        universe = self.screener.get_stock_universe()
        print(f"📊 Total stocks to analyze: {len(universe)}")
        
        # Process in smaller batches to avoid overwhelming the API
        batch_size = 10
        all_results = []
        
        for i in range(0, len(universe), batch_size):
            batch = universe[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(universe) + batch_size - 1) // batch_size
            
            print(f"📦 Processing batch {batch_num}/{total_batches}: {batch}")
            
            # Use ThreadPoolExecutor for parallel API calls
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                future_to_symbol = {
                    executor.submit(self.fetch_with_timeout, symbol): symbol 
                    for symbol in batch
                }
                
                batch_results = []
                for future in concurrent.futures.as_completed(future_to_symbol, timeout=30):
                    symbol, data, elapsed = future.result()
                    if data:
                        batch_results.append((symbol, data, elapsed))
                        print(f"✅ {symbol}: ${data.get('price', 0):.2f} ({elapsed:.1f}s)")
                    else:
                        print(f"❌ {symbol}: No data")
                
                all_results.extend(batch_results)
            
            # Small delay between batches to be respectful to API
            if i + batch_size < len(universe):
                time.sleep(1)
        
        print(f"\n📈 Successfully processed {len(all_results)} stocks")
        
        # Score and rank the results
        scored_stocks = []
        for symbol, data, elapsed in all_results:
            try:
                score, reasons = self.screener.score_stock(data)
                scored_stocks.append((symbol, data, score))
            except Exception as e:
                print(f"⚠️  Scoring error for {symbol}: {e}")
        
        # Sort by score and return top stocks
        scored_stocks.sort(key=lambda x: x[2], reverse=True)
        return scored_stocks[:limit]
    
    def display_results(self, results: list):
        """Display screening results"""
        if not results:
            print("❌ No qualifying stocks found")
            return
            
        print(f"\n🎯 TOP {len(results)} QUALIFYING STOCKS")
        print("="*60)
        print(f"{'Rank':<4} {'Symbol':<6} {'Price':<8} {'Score':<6} {'Volume':<10} {'Sector':<12}")
        print("-"*60)
        
        for i, (symbol, data, score) in enumerate(results, 1):
            price = data.get('price', 0)
            volume = data.get('volume', 0)
            sector = data.get('sector', 'Unknown')[:11]
            
            print(f"{i:<4} {symbol:<6} ${price:<7.2f} {score:<6.1f} {volume/1000:.0f}K{'':<5} {sector:<12}")
    
    def get_market_regime(self) -> str:
        """Simple market regime check"""
        try:
            import yfinance as yf
            vix = yf.Ticker("^VIX")
            vix_data = vix.history(period="5d")
            if not vix_data.empty:
                current_vix = vix_data['Close'].iloc[-1]
                if current_vix >= 25:
                    return f"🔴 HIGH-EDGE (VIX: {current_vix:.1f})"
                elif current_vix >= 20:
                    return f"🟡 NEUTRAL (VIX: {current_vix:.1f})"
                else:
                    return f"🟢 LOW-EDGE (VIX: {current_vix:.1f})"
        except:
            pass
        return "❓ UNKNOWN"

def main():
    print("🔍 DAILY STOCK SCREENER - Options 10-Delta Strategy")
    print("="*60)
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    dashboard = FastStockScreenerDashboard()
    
    # Show market regime
    regime = dashboard.get_market_regime()
    print(f"📊 Market Regime: {regime}")
    print()
    
    # Screen stocks
    start_time = time.time()
    top_stocks = dashboard.screen_top_stocks(limit=10)
    elapsed = time.time() - start_time
    
    # Display results
    dashboard.display_results(top_stocks)
    
    print(f"\n⏱️  Total screening time: {elapsed:.1f} seconds")
    print(f"💡 Ready for options strategy analysis!")

if __name__ == "__main__":
    main()