# Stock Screener System - Usage Documentation

## 📊 Overview
The Stock Screener system provides daily ranked lists of qualified instruments for the Options 10-Delta Strategy. It evaluates stocks based on multiple criteria including price range, liquidity, volatility, and options activity.

## 🎯 Three Screener Interfaces

### 1. **Daily ASCII Screener** - `daily_stock_screener.py`
**Purpose**: Quick daily text-based screening for immediate use
**Best for**: Daily morning routine, quick checks, terminal-based workflows

```bash
# Full dashboard (recommended for daily use)
python daily_stock_screener.py

# Quick top 15 picks
python daily_stock_screener.py --quick
```

**Output Features**:
- Ranked table of top 15 qualified stocks
- Market regime context (VIX-based)
- Sector breakdown analysis
- Top 5 detailed picks with reasons
- Trading guidance based on current regime

### 2. **Interactive Web Screener** - `interactive_stock_screener.py`
**Purpose**: Advanced analysis with charts and filtering
**Best for**: Detailed research, visual analysis, team collaboration

```bash
# Launch web interface
streamlit run interactive_stock_screener.py
# Access at: http://localhost:8501
```

**Features**:
- Sortable/filterable table of all qualified stocks
- Score distribution histogram
- Sector breakdown pie chart  
- IV vs Score scatter plot analysis
- Interactive filters (score threshold, sector selection)
- Detailed stock analysis panels

### 3. **Core Screener Module** - `src/screener/stock_screener.py`
**Purpose**: Programmatic access for integration with other systems
**Best for**: Custom applications, API integration, automated workflows

```python
from screener.stock_screener import StockScreener

screener = StockScreener()
results = screener.get_top_picks(20)  # Top 20 stocks

for stock in results:
    print(f"{stock.symbol}: {stock.score:.1f} points")
```

## 📈 Scoring System (100 Point Scale)

### Scoring Components:
- **Price Range (10 points)**: $10-$30 optimal, $5-$50 acceptable
- **Liquidity (15 points)**: Based on average daily volume (100K+ shares)
- **Volatility (20 points)**: 25-50% annual volatility preferred
- **Options Activity (15 points)**: Options volume and open interest
- **Implied Volatility (15 points)**: 30-50% IV range for premium collection
- **Technical Indicators (10 points)**: RSI, momentum factors
- **Put/Call Ratio (10 points)**: Fear-based premiums (>1.0 preferred)
- **Market Cap Stability (5 points)**: $100M+ market cap minimum

### Score Interpretation:
- **80+ points**: Excellent candidates - highest priority
- **70-80 points**: Good candidates - secondary priority
- **60-70 points**: Acceptable candidates - selective use
- **<60 points**: Lower priority - monitor only

## 🔍 Stock Universe (80 Stocks)
Pre-selected universe of liquid stocks across sectors:
- **Technology**: AMD, INTC, NVDA, AAPL, MSFT, etc.
- **Financial**: BAC, WFC, JPM, C, GS, etc.
- **Energy**: XOM, CVX, COP, EOG, etc.
- **Healthcare**: PFE, JNJ, MRK, GILD, etc.
- **And 6 more sectors with 8-12 stocks each**

## 🎛️ Market Regime Integration

### Trading Signals:
- **HIGH-EDGE (VIX ≥25)**: Execute top 5-10 ranked stocks
- **NEUTRAL (VIX 20-25)**: Selective trading, top 3-5 only
- **LOW-EDGE (VIX <20)**: No trading, monitoring only

### Position Guidelines:
- **Active Trading**: 4% position size, 6 max positions
- **Selective Trading**: 2-3% position size, 3-4 max positions  
- **Wait Mode**: No new positions, prepare for regime change

## 📊 Daily Workflow Integration

### Morning Routine (5 minutes):
1. Run `python daily_stock_screener.py`
2. Check market regime (VIX level)
3. Review top 5 ranked stocks
4. Note any high IV opportunities (>35%)

### Trade Selection Process:
1. **Filter by Regime**: Only proceed if VIX ≥20
2. **Use Top Rankings**: Focus on highest-scored names
3. **Verify Liquidity**: Confirm options volume >10 contracts
4. **Check Earnings**: Avoid names with earnings <7 days
5. **Sector Diversification**: Max 2 stocks per sector

### Weekly Analysis (15 minutes):
1. Launch `streamlit run interactive_stock_screener.py`
2. Review sector distribution trends
3. Analyze IV vs Score relationships
4. Update watchlist based on score changes

## 🔧 Customization Options

### Screening Criteria (modifiable in ScreenerCriteria):
```python
criteria = ScreenerCriteria(
    min_price=5.0,          # Minimum stock price
    max_price=50.0,         # Maximum stock price  
    min_volume=100000,      # Daily volume minimum
    min_market_cap=100e6,   # Market cap minimum ($100M)
    min_option_volume=10,   # Options volume minimum
    min_open_interest=100   # Options OI minimum
)
```

### Custom Stock Universe:
```python
# Add custom symbols to screen
custom_symbols = ['TSLA', 'ROKU', 'SQ', 'SHOP']
screener = StockScreener()
results = screener.screen_stocks(custom_symbols)
```

## ⚠️ Important Limitations

### Data Accuracy:
- **Options Data**: Currently simulated (replace with real options API)
- **Earnings Dates**: Limited accuracy from Yahoo Finance
- **Real-time Updates**: 15-minute delayed market data

### Usage Considerations:
- **Pre-market Use**: Run screener before market open for best results
- **Regime Changes**: Re-run when VIX crosses major thresholds (20, 25)
- **Stock Events**: Manually exclude stocks with pending events
- **Liquidity Validation**: Always verify options liquidity before trading

## 🎯 Strategy Integration

### Risk Management Alignment:
- Max 6 positions per `STRATEGY_CONFIG`
- 4% position sizing per qualified instrument
- Sector diversification (40% max per sector)
- Market cap minimums for stability

### Performance Optimization:
- Focus on score >75 during HIGH-EDGE regimes
- Emphasize IV >35% for premium collection
- Monitor P/C ratio >1.0 for fear-based opportunities
- Use RSI 30-70 range for timing entries

## 📈 Expected Usage Patterns

### High-Edge Days (VIX ≥25):
- **Screening Frequency**: 2-3 times per day
- **Focus**: Top 10 ranked instruments
- **Execution**: Rapid position entry on highest scores

### Neutral Days (VIX 20-25):
- **Screening Frequency**: Once daily (morning)
- **Focus**: Top 5 instruments with IV >35%
- **Execution**: Selective, high-conviction only

### Low-Edge Days (VIX <20):
- **Screening Frequency**: Once daily (monitoring)
- **Focus**: Identify candidates for future regimes
- **Execution**: No trading, watchlist maintenance

---

## 🚀 Quick Start Commands

```bash
# Daily morning screening
python daily_stock_screener.py

# Quick top picks  
python daily_stock_screener.py --quick

# Interactive analysis
streamlit run interactive_stock_screener.py

# Test screener module
python -c "from src.screener.stock_screener import StockScreener; s=StockScreener(); print(f'{len(s.get_top_picks(5))} stocks qualified')"
```

**Success Metric**: Use screener rankings to identify instruments that generate the validated 11.04% annual return and 77.7% win rate performance.

---

*This screener system integrates seamlessly with the Options 10-Delta Strategy's regime-based approach, providing the instrument selection foundation for systematic options trading success.*