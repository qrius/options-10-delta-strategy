"""
Interactive Stock Screener Dashboard for Options 10-Delta Strategy
Web-based interface for ranking qualified instruments
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import sys
import os
import yfinance as yf

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from live.live_data_feed import LiveDataFeed
    LIVE_DATA_AVAILABLE = True
except ImportError:
    LIVE_DATA_AVAILABLE = False

# Page config
st.set_page_config(
    page_title="Stock Screener - Options 10-Delta Strategy",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data(ttl=900)  # Cache for 15 minutes
def load_stock_universe():
    """Load universe of stocks to screen"""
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
        'WMT', 'TGT', 'HD', 'LOW', 'COST', 'NKE', 'SBUX', 'MCD'
    ]

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_stock_data(symbol):
    """Get stock data from Yahoo Finance"""
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d")
        info = ticker.info
        
        if hist.empty:
            return None
        
        current_price = hist['Close'].iloc[-1]
        volume = hist['Volume'].iloc[-1]
        
        # Calculate price change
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
            'avg_volume': info.get('averageVolume', volume),
            '52w_high': info.get('fiftyTwoWeekHigh', current_price),
            '52w_low': info.get('fiftyTwoWeekLow', current_price)
        }
    except Exception as e:
        st.error(f"Error fetching data for {symbol}: {e}")
        return None

def calculate_qualification_score(stock_data):
    """Calculate qualification score for stock"""
    score = 0.0
    factors = {}
    
    # Price Range Score (25 points)
    price = stock_data['price']
    if 5.0 <= price <= 50.0:
        if 8.0 <= price <= 30.0:
            price_score = 25
        elif price < 8.0:
            price_score = max(0, 20 - (8 - price) * 2)
        else:
            price_score = max(0, 20 - (price - 30) * 0.5)
    else:
        price_score = 0
    
    factors['Price Range'] = price_score
    score += price_score
    
    # Volume Score (20 points)
    avg_volume = stock_data['avg_volume']
    if avg_volume >= 1000000:
        volume_score = 20
    elif avg_volume >= 500000:
        volume_score = 15
    elif avg_volume >= 100000:
        volume_score = 10
    else:
        volume_score = 0
    
    # Current volume bonus
    if stock_data['volume'] > avg_volume * 1.5:
        volume_score = min(20, volume_score + 5)
    
    factors['Volume'] = volume_score
    score += volume_score
    
    # Market Cap Score (15 points)
    market_cap = stock_data['market_cap']
    if market_cap >= 50e9:
        cap_score = 15
    elif market_cap >= 10e9:
        cap_score = 12
    elif market_cap >= 1e9:
        cap_score = 8
    elif market_cap >= 100e6:
        cap_score = 4
    else:
        cap_score = 0
    
    factors['Market Cap'] = cap_score
    score += cap_score
    
    # Volatility Score (20 points)
    beta = stock_data.get('beta', 1.0)
    price_change = abs(stock_data['price_change'])
    
    if 0.8 <= beta <= 1.5:
        beta_score = 10
    elif 0.5 <= beta < 0.8 or 1.5 < beta <= 2.0:
        beta_score = 7
    else:
        beta_score = 3
    
    if 0.01 <= price_change <= 0.05:
        move_score = 10
    elif 0.005 <= price_change <= 0.08:
        move_score = 7
    else:
        move_score = 3
    
    vol_score = beta_score + move_score
    factors['Volatility'] = vol_score
    score += vol_score
    
    # Sector Score (10 points)
    sector_scores = {
        'Financial Services': 10,
        'Technology': 8,
        'Energy': 8,
        'Consumer Cyclical': 7,
        'Industrials': 6,
        'Healthcare': 5,
        'Materials': 5,
        'Real Estate': 4,
        'Communication Services': 4,
        'Consumer Defensive': 3,
        'Utilities': 2,
    }
    
    sector_score = sector_scores.get(stock_data['sector'], 3)
    factors['Sector'] = sector_score
    score += sector_score
    
    # Technical Score (10 points)
    pe_ratio = stock_data.get('pe_ratio', 0)
    
    if 8 <= pe_ratio <= 25:
        pe_score = 5
    elif 5 <= pe_ratio < 8 or 25 < pe_ratio <= 40:
        pe_score = 3
    else:
        pe_score = 1
    
    if -0.02 <= stock_data['price_change'] <= 0.02:
        momentum_score = 5
    elif -0.05 <= stock_data['price_change'] < -0.02:
        momentum_score = 4
    else:
        momentum_score = 2
    
    tech_score = pe_score + momentum_score
    factors['Technical'] = tech_score
    score += tech_score
    
    return score, factors

def screen_stocks(symbols):
    """Screen stocks and return DataFrame"""
    results = []
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, symbol in enumerate(symbols):
        status_text.text(f"Processing {symbol} ({i+1}/{len(symbols)})")
        progress_bar.progress((i + 1) / len(symbols))
        
        stock_data = get_stock_data(symbol)
        if not stock_data:
            continue
        
        # Apply basic filters
        if not (5.0 <= stock_data['price'] <= 50.0):
            continue
        
        if stock_data['avg_volume'] < 100000:
            continue
        
        score, factors = calculate_qualification_score(stock_data)
        
        result = {
            'Symbol': symbol,
            'Score': score,
            'Price': stock_data['price'],
            'Change %': stock_data['price_change'] * 100,
            'Volume': stock_data['avg_volume'],
            'Market Cap': stock_data['market_cap'],
            'Sector': stock_data['sector'],
            'Beta': stock_data.get('beta', 1.0),
            'P/E': stock_data.get('pe_ratio', 0),
            '52W Range': f"${stock_data['52w_low']:.2f} - ${stock_data['52w_high']:.2f}",
            **factors
        }
        
        results.append(result)
    
    progress_bar.empty()
    status_text.empty()
    
    if results:
        df = pd.DataFrame(results)
        df = df.sort_values('Score', ascending=False).reset_index(drop=True)
        df['Rank'] = range(1, len(df) + 1)
        return df
    else:
        return pd.DataFrame()

def main():
    st.title("🔍 Stock Screener - Options 10-Delta Strategy")
    st.markdown("**Daily ranked qualified instruments for put spread trading**")
    
    # Sidebar
    st.sidebar.header("📊 Market Context")
    
    # Get VIX data
    if LIVE_DATA_AVAILABLE:
        try:
            data_feed = LiveDataFeed()
            market_data = data_feed.get_market_data()
            vix = market_data['vix']
            
            if vix >= 25:
                regime = "🟢 HIGH-EDGE"
                recommendation = "Execute trades from top-ranked stocks"
            elif vix >= 20:
                regime = "🟡 NEUTRAL"
                recommendation = "Selective trading from top 5 only"
            else:
                regime = "🔴 LOW-EDGE"
                recommendation = "No trading - wait for VIX ≥ 25"
            
            st.sidebar.metric("VIX Level", f"{vix:.2f}")
            st.sidebar.metric("Market Regime", regime)
            st.sidebar.info(recommendation)
            
        except:
            st.sidebar.warning("Unable to fetch live VIX data")
    
    # Screening controls
    st.sidebar.header("🔧 Screening Controls")
    
    universe = load_stock_universe()
    selected_sectors = st.sidebar.multiselect(
        "Filter by Sectors",
        ["Technology", "Financial Services", "Energy", "Consumer Cyclical", 
         "Industrials", "Healthcare", "Materials", "All"],
        default=["All"]
    )
    
    min_score = st.sidebar.slider("Minimum Score", 0, 100, 50)
    max_results = st.sidebar.slider("Max Results", 10, 50, 20)
    
    # Run screening
    if st.button("🚀 Run Stock Screening", type="primary"):
        st.header("📈 Screening Results")
        
        with st.spinner("Screening stocks..."):
            df = screen_stocks(universe)
        
        if df.empty:
            st.error("No qualified stocks found!")
            return
        
        # Apply filters
        if "All" not in selected_sectors:
            df = df[df['Sector'].isin(selected_sectors)]
        
        df = df[df['Score'] >= min_score].head(max_results)
        
        if df.empty:
            st.warning("No stocks meet the selected criteria")
            return
        
        # Display results
        st.success(f"Found {len(df)} qualified instruments")
        
        # Metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Average Score", f"{df['Score'].mean():.1f}")
        with col2:
            st.metric("Top Score", f"{df['Score'].max():.1f}")
        with col3:
            st.metric("Price Range", f"${df['Price'].min():.2f} - ${df['Price'].max():.2f}")
        with col4:
            st.metric("Avg Volume", f"{df['Volume'].mean()/1e6:.1f}M")
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Score distribution
            fig_score = px.bar(
                df.head(15), 
                x='Symbol', 
                y='Score',
                title="Top 15 Stocks by Qualification Score",
                color='Score',
                color_continuous_scale='RdYlGn'
            )
            fig_score.update_layout(height=400)
            st.plotly_chart(fig_score, use_container_width=True)
        
        with col2:
            # Sector distribution
            sector_counts = df['Sector'].value_counts()
            fig_sector = px.pie(
                values=sector_counts.values,
                names=sector_counts.index,
                title="Sector Distribution"
            )
            fig_sector.update_layout(height=400)
            st.plotly_chart(fig_sector, use_container_width=True)
        
        # Detailed table
        st.header("📊 Detailed Rankings")
        
        # Format display columns
        display_df = df.copy()
        display_df['Price'] = display_df['Price'].apply(lambda x: f"${x:.2f}")
        display_df['Change %'] = display_df['Change %'].apply(lambda x: f"{x:+.1f}%")
        display_df['Volume'] = display_df['Volume'].apply(lambda x: f"{x/1e6:.1f}M" if x >= 1e6 else f"{x:,.0f}")
        display_df['Market Cap'] = display_df['Market Cap'].apply(
            lambda x: f"${x/1e9:.1f}B" if x >= 1e9 else f"${x/1e6:.0f}M"
        )
        display_df['P/E'] = display_df['P/E'].apply(lambda x: f"{x:.1f}" if x > 0 else "N/A")
        
        # Color code by score
        def highlight_score(val):
            if val >= 80:
                return 'background-color: #90EE90'  # Light green
            elif val >= 60:
                return 'background-color: #FFFFE0'  # Light yellow
            else:
                return 'background-color: #FFE4E1'  # Light red
        
        styled_df = display_df.style.applymap(highlight_score, subset=['Score'])
        st.dataframe(styled_df, use_container_width=True, height=600)
        
        # Factor analysis
        st.header("🎯 Factor Analysis")
        
        factor_cols = ['Price Range', 'Volume', 'Market Cap', 'Volatility', 'Sector', 'Technical']
        factor_df = df[['Symbol'] + factor_cols].head(10)
        
        fig_factors = go.Figure()
        
        for factor in factor_cols:
            fig_factors.add_trace(go.Bar(
                name=factor,
                x=factor_df['Symbol'],
                y=factor_df[factor]
            ))
        
        fig_factors.update_layout(
            title="Factor Score Breakdown - Top 10 Stocks",
            xaxis_title="Symbol",
            yaxis_title="Factor Score",
            barmode='stack',
            height=500
        )
        
        st.plotly_chart(fig_factors, use_container_width=True)
        
        # Top 5 recommendations
        st.header("🏆 Top 5 Recommendations")
        
        for i, (_, stock) in enumerate(df.head(5).iterrows(), 1):
            with st.expander(f"#{i} {stock['Symbol']} - Score: {stock['Score']:.1f}/100"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Price", f"${stock['Price']:.2f}")
                    st.metric("Volume", f"{stock['Volume']/1e6:.1f}M")
                
                with col2:
                    st.metric("Beta", f"{stock['Beta']:.2f}")
                    st.metric("P/E Ratio", f"{stock['P/E']:.1f}" if stock['P/E'] > 0 else "N/A")
                
                with col3:
                    st.metric("Sector", stock['Sector'])
                    st.metric("Market Cap", f"${stock['Market Cap']/1e9:.1f}B" if stock['Market Cap'] >= 1e9 else f"${stock['Market Cap']/1e6:.0f}M")
                
                # Factor breakdown
                factors = {col: stock[col] for col in factor_cols}
                fig_factor_bar = px.bar(
                    x=list(factors.keys()),
                    y=list(factors.values()),
                    title=f"{stock['Symbol']} Factor Breakdown"
                )
                st.plotly_chart(fig_factor_bar, use_container_width=True)
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"stock_screening_results_{timestamp}.csv"
        
        csv = df.to_csv(index=False)
        st.download_button(
            label="💾 Download Results as CSV",
            data=csv,
            file_name=csv_filename,
            mime="text/csv"
        )

if __name__ == "__main__":
    main()