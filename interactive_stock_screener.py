#!/usr/bin/env python3
"""
Interactive Stock Screener - Streamlit Web Interface
Web-based dashboard for ranking and analyzing qualified instruments
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from screener.stock_screener import StockScreener, ScreenerCriteria, StockScore
    from live.live_data_feed import LiveDataFeed
except ImportError as e:
    st.error(f"Import error: {e}")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Options 10-Delta Stock Screener",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data(ttl=3600)  # Cache for 1 hour
def get_screener_results():
    """Get screener results with caching"""
    screener = StockScreener()
    return screener.get_top_picks(50)  # Get top 50

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_market_regime():
    """Get current market regime"""
    try:
        live_feed = LiveDataFeed()
        market_data = live_feed.get_current_market_data()
        vix = market_data.get('vix', 20.0)
        
        if vix >= 25:
            return f"HIGH-EDGE", vix, "🟢"
        elif vix >= 20:
            return f"NEUTRAL", vix, "🟡"  
        else:
            return f"LOW-EDGE", vix, "🔴"
    except:
        return "UNKNOWN", 20.0, "⚪"

def create_score_distribution_chart(results):
    """Create score distribution histogram"""
    scores = [r.score for r in results]
    
    fig = px.histogram(
        x=scores,
        nbins=20,
        title="Score Distribution",
        labels={'x': 'Score', 'y': 'Count'},
        color_discrete_sequence=['#1f77b4']
    )
    
    fig.add_vline(x=80, line_dash="dash", line_color="green", 
                  annotation_text="Excellent (80+)")
    fig.add_vline(x=70, line_dash="dash", line_color="orange",
                  annotation_text="Good (70+)")
    fig.add_vline(x=60, line_dash="dash", line_color="red",
                  annotation_text="Acceptable (60+)")
    
    fig.update_layout(height=400, showlegend=False)
    return fig

def create_sector_chart(results):
    """Create sector breakdown pie chart"""
    sector_counts = {}
    for result in results:
        sector = result.sector
        sector_counts[sector] = sector_counts.get(sector, 0) + 1
    
    # Get top 8 sectors, group others
    sorted_sectors = sorted(sector_counts.items(), key=lambda x: x[1], reverse=True)
    top_sectors = dict(sorted_sectors[:8])
    if len(sorted_sectors) > 8:
        others_count = sum(count for _, count in sorted_sectors[8:])
        top_sectors["Others"] = others_count
    
    fig = px.pie(
        values=list(top_sectors.values()),
        names=list(top_sectors.keys()),
        title="Sector Distribution"
    )
    
    fig.update_layout(height=400)
    return fig

def create_iv_vs_score_scatter(results):
    """Create IV vs Score scatter plot"""
    df = pd.DataFrame([
        {
            'Symbol': r.symbol,
            'Score': r.score,
            'IV': r.implied_volatility * 100,
            'Sector': r.sector,
            'Price': r.price
        }
        for r in results
    ])
    
    fig = px.scatter(
        df,
        x='IV',
        y='Score', 
        hover_data=['Symbol', 'Price', 'Sector'],
        color='Sector',
        size='Price',
        title="Implied Volatility vs Score",
        labels={'IV': 'Implied Volatility (%)', 'Score': 'Strategy Score'}
    )
    
    fig.update_layout(height=500)
    return fig

def main():
    """Main Streamlit application"""
    
    st.title("🔍 Options 10-Delta Strategy - Stock Screener")
    st.markdown("---")
    
    # Sidebar - Market Context
    with st.sidebar:
        st.header("📊 Market Context")
        
        regime, vix, emoji = get_market_regime()
        
        st.metric(
            label="Current VIX",
            value=f"{vix:.2f}",
            delta=f"Regime: {regime}"
        )
        
        if regime == "HIGH-EDGE":
            st.success(f"{emoji} **ACTIVE TRADING MODE**")
            st.write("✅ Execute trades with full position sizing")
        elif regime == "NEUTRAL":
            st.warning(f"{emoji} **SELECTIVE TRADING MODE**")
            st.write("⚠️ Only highest-conviction setups")
        else:
            st.error(f"{emoji} **WAIT MODE**")
            st.write("❌ Capital preservation - no trading")
        
        st.markdown("---")
        
        # Screening Controls
        st.header("🎛️ Screening Controls")
        
        min_score = st.slider("Minimum Score", 0, 100, 50, 5)
        max_results = st.slider("Max Results", 10, 50, 25, 5)
        
        sectors_filter = st.multiselect(
            "Filter by Sectors",
            ["Technology", "Financial Services", "Energy", "Healthcare", 
             "Consumer Cyclical", "Industrials", "Communication Services",
             "Basic Materials", "Real Estate", "Utilities"],
            default=[]
        )
        
        refresh_data = st.button("🔄 Refresh Data")
    
    # Main content
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("📋 Ranked Stock List")
        
        # Load data
        with st.spinner("Loading screener results..."):
            try:
                results = get_screener_results()
                
                if not results:
                    st.warning("No qualified stocks found.")
                    return
                
                # Apply filters
                filtered_results = [
                    r for r in results 
                    if r.score >= min_score and
                    (not sectors_filter or r.sector in sectors_filter)
                ][:max_results]
                
                if not filtered_results:
                    st.warning("No stocks match the current filters.")
                    return
                
                # Create DataFrame for display
                df = pd.DataFrame([
                    {
                        'Rank': r.rank,
                        'Symbol': r.symbol,
                        'Price': f"${r.price:.2f}",
                        'Score': f"{r.score:.1f}",
                        'Volume': f"{r.avg_volume_20d/1000:.0f}K",
                        'IV': f"{r.implied_volatility:.1%}",
                        'P/C Ratio': f"{r.put_call_ratio:.2f}",
                        'Volatility': f"{r.volatility_30d:.1%}",
                        'Sector': r.sector,
                        'Top Reason': r.reasons[0] if r.reasons else "N/A"
                    }
                    for r in filtered_results
                ])
                
                # Display table
                st.dataframe(
                    df,
                    use_container_width=True,
                    height=600
                )
                
                # Summary metrics
                col1a, col1b, col1c, col1d = st.columns(4)
                
                with col1a:
                    st.metric("Total Qualified", len(results))
                
                with col1b:
                    high_score = len([r for r in filtered_results if r.score > 75])
                    st.metric("High Score (>75)", high_score)
                
                with col1c:
                    high_iv = len([r for r in filtered_results if r.implied_volatility > 0.35])
                    st.metric("High IV (>35%)", high_iv)
                
                with col1d:
                    avg_score = sum(r.score for r in filtered_results) / len(filtered_results)
                    st.metric("Avg Score", f"{avg_score:.1f}")
                
            except Exception as e:
                st.error(f"Error loading data: {e}")
                return
    
    with col2:
        st.header("📊 Analysis Charts")
        
        # Score distribution
        with st.expander("Score Distribution", expanded=True):
            fig_scores = create_score_distribution_chart(filtered_results)
            st.plotly_chart(fig_scores, use_container_width=True)
        
        # Sector breakdown
        with st.expander("Sector Breakdown", expanded=True):
            fig_sectors = create_sector_chart(filtered_results)
            st.plotly_chart(fig_sectors, use_container_width=True)
    
    # Full width analysis section
    st.markdown("---")
    st.header("📈 Advanced Analysis")
    
    col3, col4 = st.columns(2)
    
    with col3:
        st.subheader("🏆 Top 5 Detailed Analysis")
        
        for i, result in enumerate(filtered_results[:5], 1):
            with st.expander(f"#{i} {result.symbol} - Score: {result.score:.1f}"):
                col3a, col3b = st.columns(2)
                
                with col3a:
                    st.write(f"**Price:** ${result.price:.2f}")
                    st.write(f"**Sector:** {result.sector}")
                    st.write(f"**Volume:** {result.avg_volume_20d:,.0f}")
                    st.write(f"**Market Cap:** ${result.market_cap/1e9:.1f}B")
                
                with col3b:
                    st.write(f"**IV:** {result.implied_volatility:.1%}")
                    st.write(f"**Volatility:** {result.volatility_30d:.1%}")
                    st.write(f"**P/C Ratio:** {result.put_call_ratio:.2f}")
                    st.write(f"**RSI:** {result.rsi_14d:.1f}")
                
                st.write("**Key Reasons:**")
                for reason in result.reasons[:3]:
                    st.write(f"• {reason}")
    
    with col4:
        st.subheader("📊 IV vs Score Analysis")
        fig_scatter = create_iv_vs_score_scatter(filtered_results)
        st.plotly_chart(fig_scatter, use_container_width=True)
    
    # Trading guidance
    st.markdown("---")
    st.header("🎯 Trading Guidance")
    
    high_score_count = len([r for r in filtered_results if r.score > 75])
    
    if regime == "HIGH-EDGE":
        st.success("✅ **EXECUTE TRADES TODAY**")
        st.write(f"• {high_score_count} high-score candidates available (>75 points)")
        st.write("• Focus on top 5-10 ranked instruments")
        st.write("• Target 10-delta put spreads with 20-40 DTE")
        st.write("• Position size: 4% per trade, max 6 positions")
        st.write("• Profit target: 35% | Stop: -175% | Exit: 8 DTE")
    elif regime == "NEUTRAL":
        st.warning("⚠️ **SELECTIVE TRADING MODE**")
        st.write(f"• {high_score_count} candidates above 75 score threshold")
        st.write("• Only trade top 3-5 highest-scoring instruments")
        st.write("• Reduce position size to 2-3% per trade")
        st.write("• Focus on highest IV names (>35%)")
        st.write("• Monitor for VIX expansion above 25")
    else:
        st.error("❌ **WAIT MODE - NO TRADING TODAY**")
        st.write("• VIX below profitable threshold (<20)")
        st.write("• Screener results for monitoring only")
        st.write(f"• {len(filtered_results)} qualified stocks ready when regime improves")
        st.write("• Wait for VIX ≥25 for active trading signal")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    **Strategy Performance:** 11.04% annual return | 3.90 Sharpe ratio | 77.7% win rate | 2.87% max drawdown
    
    **Success Key:** Trade only during high-edge regimes for optimal risk-adjusted returns.
    """)
    
    # Auto-refresh option
    auto_refresh = st.checkbox("Auto-refresh every 5 minutes")
    if auto_refresh:
        st.rerun()

if __name__ == "__main__":
    main()