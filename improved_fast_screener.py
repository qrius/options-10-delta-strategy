#!/usr/bin/env python3
"""
Improved Fast Daily Screener - Better stock universe and error handling
"""
import sys
sys.path.append('/Users/ll/Sandbox/Options 10 Delta Strategy')

from src.screener.stock_screener import StockScreener, ScreenerCriteria
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import concurrent.futures
import time

class ImprovedFastScreener:
    def __init__(self):
        self.screener = StockScreener()
        
    def get_reliable_universe(self):
        """Get a curated list of liquid stocks with reliable data"""
        # Focus on high-volume, well-known stocks in target price range
        universe = [
            # Financial - typically liquid and in range
            'BAC', 'WFC', 'C', 'USB', 'PNC', 'KEY', 'FITB', 'RF',
            
            # Energy - often in target range  
            'XOM', 'CVX', 'COP', 'EOG', 'PSX', 'VLO', 'MPC', 'SLB',
            
            # Basic Materials
            'FCX', 'AA', 'CLF', 'VALE', 'MT', 'NUE', 'STLD',
            
            # Consumer Discretionary
            'F', 'GM', 'AAL', 'UAL', 'DAL', 'CCL', 'NCLH', 'MGM',
            
            # Communications & Media  
            'T', 'VZ', 'CMCSA', 'PARA', 'DISH',
            
            # Utilities
            'EXC', 'SO', 'DUK', 'NEE', 'AEP', 'D', 'XEL',
            
            # Healthcare/Pharma
            'PFE', 'BMY', 'GILD', 'MRK', 'JNJ', 'ABBV',
            
            # Technology (some in range)
            'INTC', 'MU', 'AMD', 'NVDA', 'ORCL', 'CSCO',
            
            # REITs
            'REYN', 'SPG', 'O', 'MPW', 'AGNC',
            
            # Consumer Staples
            'KO', 'PEP', 'PM', 'MO', 'BTI',
            
            # ETFs that track sectors (often in range)
            'XLF', 'XLE', 'XLU', 'XLB', 'XRT'
        ]
        return universe
    
    def simple_fetch_data(self, symbol: str):
        """Simplified data fetching with better error handling"""
        try:
            ticker = yf.Ticker(symbol)
            
            # Try to get recent price data first (fastest)
            hist = ticker.history(period="5d")
            if hist.empty:
                return None
                
            price = hist['Close'].iloc[-1]
            volume = hist['Volume'].iloc[-1]
            
            # Basic price filter (5-50 range)
            if not (5 <= price <= 50):
                return None
                
            # Basic volume filter
            if volume < 100000:
                return None
            
            # Try to get additional info (but don't fail if it doesn't work)
            try:
                info = ticker.info
                sector = info.get('sector', 'Unknown')
                market_cap = info.get('marketCap', 0)
            except:
                sector = 'Unknown'
                market_cap = 0
            
            # Calculate simple volatility
            returns = hist['Close'].pct_change().dropna()
            volatility = returns.std() * np.sqrt(252) if len(returns) > 1 else 0.3
            
            return {
                'symbol': symbol,
                'price': float(price),
                'volume': int(volume),
                'sector': sector,
                'market_cap': market_cap,
                'volatility_30d': volatility,
                'avg_volume_20d': int(volume),  # Simplified
                'rsi_14d': 50.0,  # Default neutral RSI
                'beta': 1.0,
                'earnings_date': None,
                'put_call_ratio': 1.0,  # Default
                'implied_volatility': volatility * 1.2,  # Estimate
                'options_volume': int(volume * 0.1)  # Estimate
            }
            
        except Exception as e:
            print(f"❌ {symbol}: {str(e)[:50]}...")
            return None
    
    def screen_fast(self, limit=10):
        """Fast screening with improved error handling"""
        print("🔍 IMPROVED FAST SCREENER")
        print("="*50)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get VIX for regime detection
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
                print(f"📊 Market Regime: {regime}")
        except:
            print("📊 Market Regime: ❓ VIX unavailable")
        
        universe = self.get_reliable_universe()
        print(f"\n🎯 Screening {len(universe)} reliable stocks...")
        
        # Process in parallel with timeout
        successful_fetches = []
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            future_to_symbol = {
                executor.submit(self.simple_fetch_data, symbol): symbol 
                for symbol in universe
            }
            
            for future in concurrent.futures.as_completed(future_to_symbol, timeout=30):
                symbol = future_to_symbol[future]
                try:
                    data = future.result(timeout=5)
                    if data:
                        print(f"✅ {symbol}: ${data['price']:.2f}")
                        successful_fetches.append(data)
                    else:
                        print(f"❌ {symbol}: Filtered out")
                except Exception as e:
                    print(f"❌ {symbol}: Error")
        
        print(f"\n📈 Successfully processed {len(successful_fetches)} stocks")
        
        # Score the stocks
        scored_stocks = []
        for data in successful_fetches:
            try:
                score, reasons = self.screener.score_stock(data)
                scored_stocks.append({
                    'symbol': data['symbol'],
                    'price': data['price'],
                    'score': score,
                    'volume': data['volume'],
                    'sector': data['sector'],
                    'reasons': reasons[:2]  # Top 2 reasons
                })
            except Exception as e:
                print(f"⚠️  Scoring error for {data['symbol']}: {e}")
        
        # Sort and display top results
        scored_stocks.sort(key=lambda x: x['score'], reverse=True)
        top_stocks = scored_stocks[:limit]
        
        if top_stocks:
            print(f"\n🏆 TOP {len(top_stocks)} QUALIFIED STOCKS")
            print("-" * 70)
            print(f"{'Rank':<4} {'Symbol':<6} {'Price':<8} {'Score':<6} {'Volume':<10} {'Sector':<12}")
            print("-" * 70)
            
            for i, stock in enumerate(top_stocks, 1):
                volume_k = stock['volume'] / 1000
                print(f"{i:<4} {stock['symbol']:<6} ${stock['price']:<7.2f} {stock['score']:<6.1f} {volume_k:<9.0f}K {stock['sector'][:11]:<12}")
        else:
            print("\n❌ No qualifying stocks found")
        
        return top_stocks

def main():
    screener = ImprovedFastScreener()
    results = screener.screen_fast(limit=15)
    
    if results:
        print(f"\n💡 Best opportunities today:")
        for stock in results[:5]:
            reasons = ", ".join(stock.get('reasons', ['Good fundamentals']))
            print(f"   🎯 {stock['symbol']}: {reasons}")
    
    print(f"\n⏱️  Ready for options strategy analysis!")

if __name__ == "__main__":
    main()