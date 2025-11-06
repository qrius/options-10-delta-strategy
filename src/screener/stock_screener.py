"""
Stock Screener for Options 10-Delta Strategy
Ranks and filters stocks based on strategy criteria
"""
import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, NamedTuple
from datetime import datetime, date, timedelta
from dataclasses import dataclass
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ScreenerCriteria:
    """Screening criteria configuration"""
    min_price: float = 5.0
    max_price: float = 50.0
    min_volume: int = 100000
    min_market_cap: float = 100000000  # $100M
    min_option_volume: int = 10
    min_open_interest: int = 100
    max_earnings_move: float = 0.20  # 20%
    require_earnings: bool = True


@dataclass 
class StockScore:
    """Stock scoring result"""
    symbol: str
    price: float
    score: float
    rank: int
    volume: int
    market_cap: float
    avg_volume_20d: float
    volatility_30d: float
    rsi_14d: float
    beta: float
    options_volume: int
    put_call_ratio: float
    implied_volatility: float
    earnings_date: Optional[date]
    sector: str
    reasons: List[str]  # Why it scored well/poorly
    

class StockScreener:
    """Screen and rank stocks for 10-delta put strategy"""
    
    def __init__(self, criteria: ScreenerCriteria = None):
        self.criteria = criteria or ScreenerCriteria()
        self.cache = {}  # Simple caching for repeated requests
        
    def get_stock_universe(self) -> List[str]:
        """Get stock universe for screening"""
        # Common liquid stocks in target price range
        # In production, this would come from a broader universe
        universe = [
            # Technology
            'AMD', 'INTC', 'MU', 'NVDA', 'TSM', 'AAPL', 'MSFT', 'GOOGL',
            
            # Financial 
            'BAC', 'WFC', 'JPM', 'C', 'GS', 'MS', 'USB', 'PNC',
            
            # Energy
            'XOM', 'CVX', 'COP', 'EOG', 'PSX', 'VLO', 'MPC', 'PXD',
            
            # Consumer/Retail
            'F', 'GM', 'AAL', 'UAL', 'DAL', 'CCL', 'NCLH', 'MGM',
            
            # Healthcare/Biotech
            'PFE', 'JNJ', 'MRK', 'ABBV', 'BMY', 'GILD', 'BIIB', 'AMGN',
            
            # Industrials
            'CAT', 'DE', 'BA', 'GE', 'MMM', 'HON', 'RTX', 'LMT',
            
            # Communications
            'T', 'VZ', 'TMUS', 'CMCSA', 'DIS', 'NFLX', 'META', 'SNAP',
            
            # Materials
            'FCX', 'NEM', 'GOLD', 'AA', 'X', 'CLF', 'MT', 'VALE',
            
            # Real Estate/REITs
            'SPG', 'PLD', 'AMT', 'CCI', 'EQIX', 'PSA', 'O', 'REYN',
            
            # Utilities
            'NEE', 'SO', 'DUK', 'AEP', 'EXC', 'XEL', 'PEG', 'SRE'
        ]
        
        return universe
    
    def fetch_stock_data(self, symbol: str) -> Optional[Dict]:
        """Fetch comprehensive stock data"""
        try:
            # Check cache first
            cache_key = f"{symbol}_{datetime.now().strftime('%Y%m%d')}"
            if cache_key in self.cache:
                return self.cache[cache_key]
            
            ticker = yf.Ticker(symbol)
            
            # Get basic info
            info = ticker.info
            if not info:
                return None
                
            # Get historical data for calculations
            hist = ticker.history(period="3mo")
            if hist.empty:
                return None
                
            current_price = hist['Close'].iloc[-1]
            
            # Calculate metrics
            returns = hist['Close'].pct_change().dropna()
            volatility_30d = returns.tail(30).std() * np.sqrt(252) if len(returns) >= 30 else 0
            
            # RSI calculation
            rsi_14d = self.calculate_rsi(hist['Close'], 14)
            
            # Volume metrics
            avg_volume_20d = hist['Volume'].tail(20).mean()
            current_volume = hist['Volume'].iloc[-1]
            
            # Price range check
            if not (self.criteria.min_price <= current_price <= self.criteria.max_price):
                return None
                
            # Volume check
            if avg_volume_20d < self.criteria.min_volume:
                return None
            
            data = {
                'symbol': symbol,
                'price': current_price,
                'volume': int(current_volume),
                'avg_volume_20d': int(avg_volume_20d),
                'market_cap': info.get('marketCap', 0),
                'volatility_30d': volatility_30d,
                'rsi_14d': rsi_14d,
                'beta': info.get('beta', 1.0),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'earnings_date': self.parse_earnings_date(info.get('earningsDate')),
                'forward_pe': info.get('forwardPE'),
                'book_value': info.get('bookValue'),
                'debt_to_equity': info.get('debtToEquity'),
            }
            
            # Add options data (simulated for now - would use real options API)
            options_data = self.simulate_options_data(symbol, current_price)
            data.update(options_data)
            
            # Cache the result
            self.cache[cache_key] = data
            
            return data
            
        except Exception as e:
            logger.warning(f"Error fetching data for {symbol}: {e}")
            return None
    
    def calculate_rsi(self, prices: pd.Series, window: int = 14) -> float:
        """Calculate RSI indicator"""
        try:
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi.iloc[-1] if not rsi.empty else 50.0
        except:
            return 50.0  # Neutral RSI if calculation fails
    
    def parse_earnings_date(self, earnings_info) -> Optional[date]:
        """Parse earnings date from Yahoo Finance data"""
        try:
            if earnings_info and len(earnings_info) > 0:
                # earnings_info is usually a list with datetime objects
                return earnings_info[0].date() if hasattr(earnings_info[0], 'date') else None
        except:
            pass
        return None
    
    def simulate_options_data(self, symbol: str, price: float) -> Dict:
        """Simulate options data (replace with real options API)"""
        # This simulates realistic options data based on stock characteristics
        # In production, use real options data from broker API or data provider
        
        base_iv = 0.25 + (0.15 * np.random.random())  # 25-40% IV range
        
        # Higher volatility stocks tend to have higher IV
        vol_multiplier = 1 + (0.5 * np.random.random())
        if 'BIIB' in symbol or 'AMD' in symbol or 'NVDA' in symbol:
            vol_multiplier *= 1.3
            
        implied_volatility = base_iv * vol_multiplier
        
        # Options volume simulation (higher for more popular stocks)
        popular_stocks = ['AAPL', 'TSLA', 'AMD', 'NVDA', 'SPY', 'QQQ']
        base_volume = 100 if symbol in popular_stocks else 20
        options_volume = int(base_volume * (1 + np.random.random() * 2))
        
        # Put/call ratio simulation
        put_call_ratio = 0.7 + (0.6 * np.random.random())  # 0.7 to 1.3 range
        
        return {
            'options_volume': options_volume,
            'implied_volatility': implied_volatility,
            'put_call_ratio': put_call_ratio,
            'open_interest': options_volume * 5,  # Rough approximation
        }
    
    def score_stock(self, data: Dict) -> Tuple[float, List[str]]:
        """Score stock based on strategy criteria"""
        score = 0.0
        reasons = []
        
        # Price range (10 points max)
        price = data['price']
        if 10 <= price <= 30:
            score += 10
            reasons.append(f"Optimal price range (${price:.2f})")
        elif 5 <= price <= 50:
            score += 7
            reasons.append(f"Good price range (${price:.2f})")
        else:
            score += 2
            reasons.append(f"Acceptable price (${price:.2f})")
        
        # Liquidity (15 points max)
        volume_score = min(15, (data['avg_volume_20d'] / 100000) * 5)
        score += volume_score
        if volume_score >= 10:
            reasons.append(f"Excellent liquidity ({data['avg_volume_20d']:,.0f} avg volume)")
        elif volume_score >= 5:
            reasons.append(f"Good liquidity ({data['avg_volume_20d']:,.0f} avg volume)")
        
        # Volatility (20 points max)
        vol = data['volatility_30d']
        if 0.25 <= vol <= 0.50:
            vol_score = 20
            reasons.append(f"Optimal volatility ({vol:.1%})")
        elif 0.20 <= vol <= 0.60:
            vol_score = 15
            reasons.append(f"Good volatility ({vol:.1%})")
        elif vol > 0.15:
            vol_score = 10
            reasons.append(f"Acceptable volatility ({vol:.1%})")
        else:
            vol_score = 5
            reasons.append(f"Low volatility ({vol:.1%})")
        score += vol_score
        
        # Options activity (15 points max)
        opt_vol = data.get('options_volume', 0)
        opt_score = min(15, (opt_vol / 50) * 15)
        score += opt_score
        if opt_score >= 10:
            reasons.append(f"High options volume ({opt_vol})")
        elif opt_score >= 5:
            reasons.append(f"Moderate options volume ({opt_vol})")
        
        # Implied Volatility (15 points max)
        iv = data.get('implied_volatility', 0.25)
        if 0.30 <= iv <= 0.50:
            iv_score = 15
            reasons.append(f"High IV for premium collection ({iv:.1%})")
        elif 0.25 <= iv <= 0.35 or 0.45 <= iv <= 0.60:
            iv_score = 10
            reasons.append(f"Good IV ({iv:.1%})")
        else:
            iv_score = 5
            reasons.append(f"Moderate IV ({iv:.1%})")
        score += iv_score
        
        # Technical indicators (10 points max)
        rsi = data.get('rsi_14d', 50)
        if 30 <= rsi <= 70:
            score += 5
            reasons.append(f"Neutral RSI ({rsi:.1f})")
        elif rsi < 40 or rsi > 60:
            score += 3
            reasons.append(f"Trending RSI ({rsi:.1f})")
        
        # Put/call ratio (10 points max)
        pcr = data.get('put_call_ratio', 1.0)
        if 0.8 <= pcr <= 1.2:
            score += 5
            reasons.append(f"Balanced put/call ratio ({pcr:.2f})")
        elif pcr > 1.0:
            score += 7
            reasons.append(f"Fear-driven P/C ratio ({pcr:.2f})")
        
        # Market cap stability (5 points max)
        market_cap = data.get('market_cap', 0)
        if market_cap > 1e9:  # > $1B
            score += 5
            reasons.append("Large cap stability")
        elif market_cap > 300e6:  # > $300M
            score += 3
            reasons.append("Mid cap")
        
        return score, reasons
    
    def screen_stocks(self, symbols: List[str] = None) -> List[StockScore]:
        """Screen stocks and return ranked results"""
        if symbols is None:
            symbols = self.get_stock_universe()
        
        results = []
        
        logger.info(f"Screening {len(symbols)} stocks...")
        
        for i, symbol in enumerate(symbols):
            if i % 10 == 0:
                logger.info(f"Progress: {i}/{len(symbols)} stocks processed")
                
            data = self.fetch_stock_data(symbol)
            if not data:
                continue
                
            # Apply hard filters
            if data['market_cap'] < self.criteria.min_market_cap:
                continue
                
            if data['avg_volume_20d'] < self.criteria.min_volume:
                continue
            
            # Score the stock
            score, reasons = self.score_stock(data)
            
            stock_score = StockScore(
                symbol=symbol,
                price=data['price'],
                score=score,
                rank=0,  # Will be set after sorting
                volume=data['volume'],
                market_cap=data['market_cap'],
                avg_volume_20d=data['avg_volume_20d'],
                volatility_30d=data['volatility_30d'],
                rsi_14d=data['rsi_14d'],
                beta=data.get('beta', 1.0),
                options_volume=data.get('options_volume', 0),
                put_call_ratio=data.get('put_call_ratio', 1.0),
                implied_volatility=data.get('implied_volatility', 0.25),
                earnings_date=data.get('earnings_date'),
                sector=data.get('sector', 'Unknown'),
                reasons=reasons
            )
            
            results.append(stock_score)
        
        # Sort by score and assign ranks
        results.sort(key=lambda x: x.score, reverse=True)
        for i, result in enumerate(results):
            result.rank = i + 1
        
        logger.info(f"Screening complete. {len(results)} stocks qualified.")
        
        return results
    
    def get_top_picks(self, count: int = 20) -> List[StockScore]:
        """Get top N stock picks"""
        all_results = self.screen_stocks()
        return all_results[:count]
    
    def filter_by_sector(self, results: List[StockScore], 
                        sectors: List[str]) -> List[StockScore]:
        """Filter results by sector"""
        return [r for r in results if r.sector in sectors]
    
    def filter_by_score_threshold(self, results: List[StockScore], 
                                 min_score: float) -> List[StockScore]:
        """Filter results by minimum score"""
        return [r for r in results if r.score >= min_score]


def demo_screener():
    """Demo the stock screener"""
    print("🔍 Options 10-Delta Strategy - Stock Screener Demo")
    print("=" * 60)
    
    screener = StockScreener()
    
    # Test with a small universe for demo
    test_symbols = ['AAPL', 'AMD', 'BAC', 'F', 'INTC', 'PFE', 'XOM', 'T']
    
    print(f"\\nScreening {len(test_symbols)} stocks: {', '.join(test_symbols)}")
    print("Please wait...")
    
    results = screener.screen_stocks(test_symbols)
    
    print(f"\\n📊 SCREENING RESULTS - Top {len(results)} Qualified Stocks")
    print("-" * 80)
    
    for result in results:
        print(f"\\n#{result.rank:2d} {result.symbol:6s} - Score: {result.score:5.1f}")
        print(f"    Price: ${result.price:6.2f} | Vol: {result.avg_volume_20d:8,.0f} | IV: {result.implied_volatility:5.1%}")
        print(f"    Sector: {result.sector:15s} | P/C: {result.put_call_ratio:4.2f}")
        print(f"    Reasons: {', '.join(result.reasons[:2])}...")  # Show first 2 reasons


if __name__ == "__main__":
    demo_screener()