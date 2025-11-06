# Stock Screener Dashboard - Usage Guide

## 🔍 **Daily Stock Screening for Options 10-Delta Strategy**

### **Overview**
Automated screening and ranking system to identify the best qualified instruments for 10-delta put spread trading. Provides daily ranked lists based on comprehensive qualification criteria.

## 🎯 **Available Dashboards**

### 1. **Text-Based Screener** - `stock_screener_dashboard.py`
**RECOMMENDED for daily use**
- Command-line interface with ASCII tables
- Fast execution (2-3 minutes for full universe)
- Works without browser dependencies
- Saves results to `daily_stock_rankings.txt`

**Usage:**
```bash
python stock_screener_dashboard.py
```

### 2. **Web-Based Screener** - `streamlit_stock_screener.py`
**Advanced interactive analysis**
- Interactive charts and visualizations
- Filtering and sorting capabilities
- Factor analysis breakdowns
- CSV export functionality

**Usage:**
```bash
streamlit run streamlit_stock_screener.py
```

## 📊 **Qualification Scoring System (100 Points Max)**

### **Factor Breakdown:**

#### 1. **Price Range** (25 points)
- **Sweet Spot** ($8-$30): 25 points
- **Acceptable** ($5-$8, $30-$50): 12-20 points
- **Outside Range** (<$5, >$50): 0 points

#### 2. **Volume** (20 points)
- **Excellent** (1M+ avg): 20 points
- **Good** (500K-1M): 15 points  
- **Minimum** (100K-500K): 10 points
- **Low** (<100K): 0 points

#### 3. **Market Cap** (15 points)
- **Large Cap** ($50B+): 15 points
- **Mid Cap** ($10B-$50B): 12 points
- **Small Cap** ($1B-$10B): 8 points
- **Micro Cap** ($100M-$1B): 4 points

#### 4. **Volatility** (20 points)
- **Beta Component** (10 pts): Optimal 0.8-1.5
- **Price Movement** (10 pts): 1-5% daily moves preferred

#### 5. **Sector Preference** (10 points)
- **High Priority**: Financial Services (10), Technology (8), Energy (8) 
- **Medium Priority**: Consumer Cyclical (7), Industrials (6)
- **Lower Priority**: Healthcare (5), Utilities (2)

#### 6. **Technical Factors** (10 points)
- **P/E Ratio** (5 pts): 8-25 range optimal
- **Price Momentum** (5 pts): Sideways to slight downtrend preferred

## 🏆 **Interpretation Guide**

### **Score Ranges:**
- **90-100**: Excellent candidates - highest priority
- **80-89**: Very good candidates - strong qualifications  
- **70-79**: Good candidates - acceptable for selective trading
- **60-69**: Fair candidates - consider during high-edge only
- **<60**: Poor candidates - avoid

### **Market Regime Integration:**
- **HIGH-EDGE** (VIX ≥25): Trade top 10-15 ranked stocks
- **NEUTRAL** (VIX 20-25): Trade top 5 ranked stocks only
- **LOW-EDGE** (VIX <20): No trading - use for preparation

## 📈 **Sample Output Interpretation**

```
#1 XOM - Score: 96.0/100
   Price: $28.00 (+4.0%)
   Volume: 3.0M
   Market Cap: $120.0B
   Sector: Energy
   Factors: Price(25), Volume(20), Market_Cap(15), Volatility(20), Sector(8), Technical(8)
```

**Analysis:**
- **Excellent Score** (96/100) - Top priority candidate
- **Optimal Price** ($28) - Perfect for options premium collection
- **Good Volume** (3M avg) - Sufficient liquidity for execution
- **Strong Volatility** (20/20) - Good beta and recent movement
- **Energy Sector** - High-priority sector for volatility

## 🎯 **Daily Workflow**

### **Morning Routine:**
1. **Check Market Regime**: `python simple_visual_dashboard.py`
2. **Screen Stocks**: `python stock_screener_dashboard.py`  
3. **Review Rankings**: Focus on top 10-15 qualified instruments
4. **Execute Trades**: If in HIGH-EDGE regime (VIX ≥25)

### **Stock Selection Process:**
1. **Filter by Score**: Focus on 80+ scores during high-edge periods
2. **Check Liquidity**: Verify current options volume and open interest
3. **Confirm 10-Delta**: Find liquid 10-delta puts with 20-40 DTE
4. **Position Size**: 4% per trade, maximum 6 concurrent positions

## 📊 **Universe Coverage**

### **Screened Sectors:**
- **Technology**: AMD, INTC, MU, NVDA, QCOM
- **Financials**: BAC, WFC, C, JPM, GS, MS
- **Energy**: XOM, CVX, COP, EOG, SLB
- **Industrials**: CAT, DE, BA, GE, MMM
- **Consumer**: F, GM, AAL, DAL, CCL
- **Healthcare**: JNJ, PFE, GILD, BIIB
- **Materials**: FCX, NEM, AA, X, CLF
- **REITs**: SPG, AMT, PLD, EQIX

**Total Universe**: ~80 carefully selected symbols frequently trading in $5-$50 range

## ⚠️ **Important Considerations**

### **Screening Limitations:**
- **Options Chain**: Screener shows stock qualification only - verify options liquidity separately
- **Earnings Events**: Check earnings calendars - high IV before earnings can be opportunity or risk
- **Dividend Dates**: Early assignment risk increases near ex-dividend dates
- **Market Conditions**: High scores don't guarantee profitability in low-volatility environments

### **Risk Management:**
- **Diversification**: Don't concentrate in top-scoring sector
- **Position Limits**: Maximum 15% exposure to single underlying
- **Liquidity Monitoring**: Options liquidity can change rapidly during stress periods
- **Market Regime**: Only trade when VIX supports favorable risk/reward

## 🔄 **Update Frequency**

### **Recommended Schedule:**
- **Daily**: Run screener before market open (data refreshes overnight)
- **Weekly**: Review sector distribution and universe performance
- **Monthly**: Evaluate screening criteria effectiveness
- **Quarterly**: Update stock universe based on price range migrations

## 📁 **Output Files**

### **Generated Files:**
- `daily_stock_rankings.txt` - Complete ranking results
- `stock_screening_results_YYYYMMDD_HHMMSS.csv` - Exportable data
- Historical tracking for backtesting and optimization

## 🚀 **Integration with Trading**

### **Next Steps After Screening:**
1. **Options Chain Analysis**: Check 10-delta put availability
2. **Liquidity Verification**: Confirm volume and open interest
3. **Entry Timing**: Wait for high-edge market conditions
4. **Position Management**: Apply 35% profit target, -175% stop loss
5. **Portfolio Tracking**: Monitor overall exposure and correlation

---

**The stock screener provides the foundation for systematic instrument selection, but always combine with proper options analysis, market timing, and risk management for optimal results.**