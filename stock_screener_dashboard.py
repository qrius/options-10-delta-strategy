"""
Daily Stock Screener Dashboard for Options 10-Delta Strategy
Shows ranked qualified instruments based on strategy criteria
"""
import sys
import os
from datetime import datetime, date
from typing import Dict, List, Tuple, Optional
import yfinance as yf

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from live.live_data_feed import LiveDataFeed
    LIVE_DATA_AVAILABLE = True
except ImportError:
    LIVE_DATA_AVAILABLE = False

class StockScreener:
    """Screen and rank stocks for 10-delta put strategy"""
    
    def __init__(self):
        self.stock_universe = self._get_stock_universe()
        if LIVE_DATA_AVAILABLE:
            self.data_feed = LiveDataFeed()
        else:
            self.data_feed = None
    
    def _get_stock_universe(self) -> List[str]:
        """Get universe of potential stocks to screen"""
        # Core universe - stocks that frequently trade in $5-$50 range
        return [
            # Technology
            'AMD', 'INTC', 'MU', 'NVDA', 'TSM', 'QCOM', 'AMAT', 'LRCX',
            # Financial
            'BAC', 'WFC', 'C', 'JPM', 'GS', 'MS', 'USB', 'PNC', 'KEY', 'RF',
            # Energy  
            'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'HAL', 'OXY', 'MPC', 'VLO',
            # Industrial
            'CAT', 'DE', 'BA', 'GE', 'MMM', 'HON', 'UNP', 'CSX', 'FDX', 'UPS',
            # Consumer
            'F', 'GM', 'TSLA', 'AAL', 'DAL', 'UAL', 'CCL', 'RCL', 'MGM', 'WYNN',
            # Healthcare/Biotech
            'JNJ', 'PFE', 'MRK', 'GILD', 'BIIB', 'AMGN', 'BMY', 'LLY',
            # Materials
            'FCX', 'NEM', 'GOLD', 'AA', 'X', 'CLF', 'NUE', 'STLD',
            # REITs
            'SPG', 'O', 'PLD', 'AMT', 'CCI', 'EQIX', 'PSA',
            # Retail
            'WMT', 'TGT', 'HD', 'LOW', 'COST', 'NKE', 'SBUX', 'MCD',
            # Utilities
            'NEE', 'DUK', 'SO', 'D', 'AEP', 'EXC', 'XEL', 'PEG'
        ]
    
    def get_stock_data(self, symbol: str) -> Optional[Dict]:
        """Get current stock data"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="5d")
            info = ticker.info
            
            if hist.empty:
                return None
            
            current_price = hist['Close'].iloc[-1]
            volume = hist['Volume'].iloc[-1]
            
            # Calculate 5-day price change
            if len(hist) >= 2:
                price_change = (current_price - hist['Close'].iloc[-2]) / hist['Close'].iloc[-2]
            else:
                price_change = 0.0
            
            return {
                'symbol': symbol,
                'price': current_price,
                'volume': volume,
                'price_change': price_change,
                'market_cap': info.get('marketCap', 0),
                'sector': info.get('sector', 'Unknown'),
                'pe_ratio': info.get('trailingPE', 0),
                'beta': info.get('beta', 1.0),
                'avg_volume': info.get('averageVolume', volume)
            }
        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return None
    
    def calculate_qualification_score(self, stock_data: Dict) -> Tuple[float, Dict]:
        """Calculate qualification score and breakdown"""
        score = 0.0
        factors = {}
        
        # 1. Price Range Score (25 points max)
        price = stock_data['price']
        if 5.0 <= price <= 50.0:
            if 8.0 <= price <= 30.0:  # Sweet spot
                price_score = 25
            elif price < 8.0:
                price_score = 20 - (8 - price) * 2  # Penalty for very low
            else:  # price > 30
                price_score = 20 - (price - 30) * 0.5  # Penalty for high
        else:
            price_score = 0
        
        score += price_score
        factors['price'] = {'score': price_score, 'value': f"${price:.2f}"}
        
        # 2. Volume Score (20 points max)
        volume = stock_data['volume']
        avg_volume = stock_data['avg_volume']
        if avg_volume >= 1000000:  # 1M+ excellent
            volume_score = 20
        elif avg_volume >= 500000:  # 500K+ good
            volume_score = 15
        elif avg_volume >= 100000:  # 100K+ acceptable
            volume_score = 10
        else:
            volume_score = 0
        
        # Current volume bonus
        if volume > avg_volume * 1.5:  # High activity today
            volume_score += 5
        
        score += min(volume_score, 20)
        factors['volume'] = {
            'score': min(volume_score, 20), 
            'value': f"{avg_volume:,.0f} avg"
        }
        
        # 3. Market Cap Score (15 points max)
        market_cap = stock_data['market_cap']
        if market_cap >= 50e9:  # $50B+ large cap
            cap_score = 15
        elif market_cap >= 10e9:  # $10B+ mid cap
            cap_score = 12
        elif market_cap >= 1e9:  # $1B+ small cap
            cap_score = 8
        elif market_cap >= 100e6:  # $100M+ micro cap
            cap_score = 4
        else:
            cap_score = 0
        
        score += cap_score
        factors['market_cap'] = {
            'score': cap_score, 
            'value': f"${market_cap/1e9:.1f}B" if market_cap >= 1e9 else f"${market_cap/1e6:.0f}M"
        }
        
        # 4. Volatility Score (20 points max)
        beta = stock_data.get('beta', 1.0)
        price_change = abs(stock_data['price_change'])
        
        # Beta component (0-1.5 optimal for options)
        if 0.8 <= beta <= 1.5:
            beta_score = 10
        elif 0.5 <= beta < 0.8 or 1.5 < beta <= 2.0:
            beta_score = 7
        else:
            beta_score = 3
        
        # Price movement component
        if 0.01 <= price_change <= 0.05:  # 1-5% good movement
            move_score = 10
        elif 0.005 <= price_change <= 0.08:  # Decent movement
            move_score = 7
        else:
            move_score = 3
        
        vol_score = beta_score + move_score
        score += vol_score
        factors['volatility'] = {
            'score': vol_score, 
            'value': f"β={beta:.2f}, Δ={stock_data['price_change']:.1%}"
        }
        
        # 5. Sector Preference Score (10 points max)
        sector = stock_data['sector']
        sector_scores = {
            'Financial Services': 10,  # Banks often in range
            'Technology': 8,           # Tech can be volatile
            'Energy': 8,              # Cyclical, volatile
            'Consumer Cyclical': 7,    # Retail, auto
            'Industrials': 6,         # Decent options activity
            'Healthcare': 5,          # Biotech subset good
            'Materials': 5,           # Mining, metals
            'Real Estate': 4,         # REITs
            'Communication Services': 4,
            'Consumer Defensive': 3,   # Less volatile
            'Utilities': 2,           # Low volatility
        }
        
        sector_score = sector_scores.get(sector, 3)
        score += sector_score
        factors['sector'] = {'score': sector_score, 'value': sector}
        
        # 6. Technical Score (10 points max)
        pe_ratio = stock_data.get('pe_ratio', 0)
        
        # P/E scoring (reasonable valuations better for put selling)
        if 8 <= pe_ratio <= 25:  # Reasonable valuation
            pe_score = 5
        elif 5 <= pe_ratio < 8 or 25 < pe_ratio <= 40:
            pe_score = 3
        else:
            pe_score = 1
        
        # Price momentum (slight downtrend good for put selling)
        if -0.02 <= stock_data['price_change'] <= 0.02:  # Sideways
            momentum_score = 5
        elif -0.05 <= stock_data['price_change'] < -0.02:  # Slight down
            momentum_score = 4
        else:
            momentum_score = 2
        
        tech_score = pe_score + momentum_score
        score += tech_score
        factors['technical'] = {
            'score': tech_score, 
            'value': f"P/E={pe_ratio:.1f}" if pe_ratio > 0 else "P/E=N/A"
        }
        
        return score, factors
    
    def screen_stocks(self) -> List[Dict]:
        """Screen all stocks and return ranked results"""
        results = []
        
        print("📊 Screening stocks for 10-delta strategy qualification...")
        print(f"Universe: {len(self.stock_universe)} symbols")
        print("=" * 70)
        
        for i, symbol in enumerate(self.stock_universe, 1):
            print(f"Processing {symbol} ({i}/{len(self.stock_universe)})...", end=' ')
            
            stock_data = self.get_stock_data(symbol)
            if not stock_data:
                print("❌ No data")
                continue
            
            # Apply basic filters first
            if not (5.0 <= stock_data['price'] <= 50.0):
                print("❌ Price out of range")
                continue
            
            if stock_data['avg_volume'] < 100000:
                print("❌ Low volume")
                continue
            
            score, factors = self.calculate_qualification_score(stock_data)
            
            result = {
                'symbol': symbol,
                'score': score,
                'price': stock_data['price'],
                'volume': stock_data['avg_volume'],
                'market_cap': stock_data['market_cap'],
                'sector': stock_data['sector'],
                'price_change': stock_data['price_change'],
                'beta': stock_data.get('beta', 1.0),
                'factors': factors
            }
            
            results.append(result)
            print(f"✅ Score: {score:.1f}")
        
        # Sort by score descending
        results.sort(key=lambda x: x['score'], reverse=True)
        return results
    
    def generate_dashboard(self, results: List[Dict]) -> str:
        """Generate text dashboard of ranked stocks"""
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Get current VIX for context
        vix_level = "N/A"
        market_regime = "UNKNOWN"
        if LIVE_DATA_AVAILABLE and self.data_feed:
            try:
                market_data = self.data_feed.get_market_data()
                vix_level = f"{market_data['vix']:.2f}"
                if market_data['vix'] >= 25:
                    market_regime = "HIGH-EDGE 🟢"
                elif market_data['vix'] >= 20:
                    market_regime = "NEUTRAL 🟡"
                else:
                    market_regime = "LOW-EDGE 🔴"
            except:
                pass
        
        dashboard = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                    OPTIONS 10-DELTA STRATEGY - STOCK SCREENER                 ║
║                              {current_time}                             ║
╠════════════════════════════════════════════════════════════════════════════════╣

📊 MARKET CONTEXT
├─ VIX Level: {vix_level}
├─ Market Regime: {market_regime}
├─ Qualified Stocks: {len(results)}
└─ Universe Screened: {len(self.stock_universe)}

🏆 TOP 15 QUALIFIED INSTRUMENTS (Ranked by Score)
"""
        
        # Show top 15 results
        top_results = results[:15]
        
        dashboard += """
┌─────┬────────┬───────┬─────────┬──────────┬────────────┬─────────┬─────────────┐
│Rank │ Symbol │ Score │  Price  │  Volume  │ Market Cap │ Sector  │   Factors   │
├─────┼────────┼───────┼─────────┼──────────┼────────────┼─────────┼─────────────┤"""

        for i, stock in enumerate(top_results, 1):
            # Format values
            price_str = f"${stock['price']:.2f}".rjust(7)
            volume_str = f"{stock['volume']/1e6:.1f}M".rjust(8) if stock['volume'] >= 1e6 else f"{stock['volume']:,.0f}".rjust(8)
            
            if stock['market_cap'] >= 1e9:
                cap_str = f"${stock['market_cap']/1e9:.1f}B".rjust(10)
            else:
                cap_str = f"${stock['market_cap']/1e6:.0f}M".rjust(10)
            
            sector_str = stock['sector'][:7].ljust(7)
            
            # Top 3 factor scores
            factor_items = sorted(stock['factors'].items(), key=lambda x: x[1]['score'], reverse=True)[:3]
            factors_str = " ".join([f"{name[:3]}:{item['score']}" for name, item in factor_items])[:11].ljust(11)
            
            dashboard += f"""
│ {i:2d}  │ {stock['symbol']:6s} │ {stock['score']:5.1f} │{price_str} │{volume_str} │{cap_str} │{sector_str} │{factors_str} │"""

        dashboard += """
└─────┴────────┴───────┴─────────┴──────────┴────────────┴─────────┴─────────────┘

📈 SCORING BREAKDOWN (Max 100 points)
├─ Price Range (25): Optimal $8-$30, acceptable $5-$50
├─ Volume (20): 1M+ excellent, 500K+ good, 100K+ minimum
├─ Market Cap (15): Large cap preferred for stability
├─ Volatility (20): Beta 0.8-1.5 optimal, recent movement
├─ Sector (10): Financials/Tech/Energy preferred
└─ Technical (10): Reasonable P/E, price momentum

🎯 TOP 5 RECOMMENDATIONS"""

        # Detailed breakdown for top 5
        for i, stock in enumerate(top_results[:5], 1):
            dashboard += f"""

#{i} {stock['symbol']} - Score: {stock['score']:.1f}/100
├─ Price: ${stock['price']:.2f} ({stock['price_change']:+.1%} today)
├─ Volume: {stock['volume']:,.0f} avg daily
├─ Market Cap: {cap_str.strip()}
├─ Sector: {stock['sector']}
├─ Beta: {stock['beta']:.2f}
└─ Factor Scores: """
            
            for factor_name, factor_data in stock['factors'].items():
                dashboard += f"{factor_name.title()}({factor_data['score']}), "
            dashboard = dashboard.rstrip(', ')

        # Trading guidance
        if 'HIGH-EDGE' in market_regime:
            guidance = """

🚀 TRADING GUIDANCE - HIGH-EDGE REGIME
├─ ✅ EXECUTE TRADES from top-ranked stocks
├─ Target top 10 names for best risk/reward
├─ Look for 10-delta puts with 20-40 DTE
├─ Position size: 4% per trade, max 6 positions
└─ Focus on highest volume names for best fills"""
        elif 'NEUTRAL' in market_regime:
            guidance = """

⚖️ TRADING GUIDANCE - NEUTRAL REGIME
├─ 🟡 SELECTIVE TRADING from top 5 names only
├─ Reduce position size to 2-3% per trade
├─ Focus on highest-scoring names only
├─ Monitor for VIX expansion above 25
└─ Prepare for increased activity"""
        else:
            guidance = """

❄️ TRADING GUIDANCE - LOW-EDGE REGIME
├─ ❌ NO TRADING recommended
├─ VIX below profitable threshold (20)
├─ Use this time for preparation and analysis
├─ Monitor top-ranked names for future opportunities
└─ Wait for VIX ≥ 25 for high-edge conditions"""

        dashboard += guidance

        dashboard += f"""

📊 MARKET INSIGHTS
├─ Average Score: {sum(s['score'] for s in results)/len(results):.1f}
├─ Top Sectors: {', '.join(set(s['sector'] for s in top_results[:5]))}
├─ Price Range: ${min(s['price'] for s in results):.2f} - ${max(s['price'] for s in results):.2f}
└─ Next Update: Run again before market open

╚════════════════════════════════════════════════════════════════════════════════╝
"""
        
        return dashboard

def main():
    """Run the stock screener dashboard"""
    print("🔍 Initializing Options 10-Delta Stock Screener...")
    
    screener = StockScreener()
    results = screener.screen_stocks()
    
    if not results:
        print("❌ No qualified stocks found!")
        return
    
    dashboard = screener.generate_dashboard(results)
    print(dashboard)
    
    # Save to file for reference
    with open('daily_stock_rankings.txt', 'w') as f:
        f.write(dashboard)
    print(f"\n💾 Results saved to 'daily_stock_rankings.txt'")

if __name__ == "__main__":
    main()