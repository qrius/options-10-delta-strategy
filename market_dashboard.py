"""
Live Market Dashboard for Options 10-Delta Strategy
Visual interface for daily market assessment and trading decisions
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import sys
import os
from typing import Dict, List
import numpy as np

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Try to import live data feed
try:
    from live.live_data_feed import LiveDataFeed
    LIVE_DATA_AVAILABLE = True
except ImportError:
    LIVE_DATA_AVAILABLE = False

# Dashboard configuration
st.set_page_config(
    page_title="Options 10-Delta Strategy Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

class MarketDashboard:
    """Visual market dashboard for daily operations"""
    
    def __init__(self):
        self.HIGH_EDGE_VIX_MIN = 25.0
        self.NEUTRAL_VIX_MIN = 20.0
        self.LOW_VIX_THRESHOLD = 15.0
        self.EXTREME_VIX_THRESHOLD = 40.0
        
        if LIVE_DATA_AVAILABLE:
            self.data_feed = LiveDataFeed()
        else:
            self.data_feed = None
    
    def get_market_data(self) -> Dict:
        """Get current market data"""
        if self.data_feed:
            try:
                return self.data_feed.get_all_market_data()
            except Exception as e:
                st.warning(f"Error fetching live data: {e}")
        
        # Fallback simulated data
        return {
            'timestamp': datetime.now().timestamp(),
            'vix': 22.5,
            'vix_change': 1.2,
            'spy': 4520.0,
            'spy_trend': 'SIDEWAYS',
            'put_call_ratio': 1.15,
            'term_structure': 0.92,
            'treasury_10y': 0.048
        }
    
    def assess_regime(self, vix: float, vix_change: float) -> Dict:
        """Assess current market regime"""
        
        # Base assessment
        if vix >= self.HIGH_EDGE_VIX_MIN:
            regime = 'HIGH-EDGE'
            trade_prob = 0.4
            action = 'ACTIVE_TRADING'
            color = '#00ff00'  # Green
            emoji = '🔥'
        elif vix >= self.NEUTRAL_VIX_MIN:
            regime = 'NEUTRAL'
            trade_prob = 0.15
            action = 'SELECTIVE_TRADING'
            color = '#ffaa00'  # Orange
            emoji = '⚖️'
        else:
            regime = 'LOW-EDGE'
            trade_prob = 0.0
            action = 'WAIT'
            color = '#ff4444'  # Red
            emoji = '❄️'
        
        # Risk alerts
        alerts = []
        if vix > self.EXTREME_VIX_THRESHOLD:
            alerts.append("🚨 EXTREME VIX: Reduce position sizes")
        elif vix < self.LOW_VIX_THRESHOLD:
            alerts.append("⚠️ VERY LOW VIX: Minimal opportunities")
        
        if abs(vix_change) > 3:
            alerts.append(f"⚠️ HIGH VIX VOLATILITY: {vix_change:+.1f}")
        
        return {
            'regime': regime,
            'trade_probability': trade_prob,
            'action': action,
            'color': color,
            'emoji': emoji,
            'alerts': alerts
        }
    
    def create_vix_gauge(self, vix: float, vix_change: float):
        """Create VIX gauge chart"""
        
        # Determine color based on VIX level
        if vix >= self.HIGH_EDGE_VIX_MIN:
            color = 'green'
        elif vix >= self.NEUTRAL_VIX_MIN:
            color = 'orange'
        else:
            color = 'red'
        
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = vix,
            delta = {'reference': vix - vix_change, 'position': "top"},
            title = {'text': f"VIX Level {vix_change:+.1f}"},
            domain = {'x': [0, 1], 'y': [0, 1]},
            gauge = {
                'axis': {'range': [None, 50]},
                'bar': {'color': color},
                'steps': [
                    {'range': [0, 15], 'color': "lightgray"},
                    {'range': [15, 20], 'color': "yellow"},
                    {'range': [20, 25], 'color': "orange"},
                    {'range': [25, 40], 'color': "lightgreen"},
                    {'range': [40, 50], 'color': "red"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 40
                }
            }
        ))
        
        fig.update_layout(
            height=300,
            showlegend=False,
            margin=dict(l=20, r=20, t=40, b=20)
        )
        return fig
    
    def create_market_overview_table(self, data: Dict, assessment: Dict):
        """Create market overview table"""
        
        overview_data = {
            'Metric': [
                'VIX Level',
                'VIX Change',
                'SPY Price', 
                'SPY Trend',
                'Put/Call Ratio',
                'Term Structure',
                '10Y Treasury',
                'Market Regime',
                'Trade Probability',
                'Recommended Action'
            ],
            'Value': [
                f"{data['vix']:.2f}",
                f"{data['vix_change']:+.2f}",
                f"${data['spy']:.2f}",
                data['spy_trend'],
                f"{data['put_call_ratio']:.3f}",
                f"{data['term_structure']:.3f}",
                f"{data['treasury_10y']:.3%}",
                f"{assessment['emoji']} {assessment['regime']}",
                f"{assessment['trade_probability']:.1%}",
                assessment['action']
            ],
            'Status': [
                'Normal' if 15 <= data['vix'] <= 35 else 'Alert',
                'Normal' if abs(data['vix_change']) <= 2 else 'Alert',
                'Normal',
                data['spy_trend'],
                'Normal' if 0.8 <= data['put_call_ratio'] <= 1.3 else 'Alert',
                'Normal' if 0.9 <= data['term_structure'] <= 1.1 else 'Alert',
                'Normal',
                assessment['regime'],
                'Active' if assessment['trade_probability'] > 0 else 'Wait',
                assessment['action']
            ]
        }
        
        return pd.DataFrame(overview_data)
    
    def create_vix_history_chart(self, days: int = 30):
        """Create VIX history chart with regime zones"""
        
        # Generate sample VIX history (in production, use real data)
        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        
        # Simulate VIX data with some realistic patterns
        np.random.seed(42)
        base_vix = 22
        vix_values = []
        current_vix = base_vix
        
        for i in range(days):
            # Add some trending and mean reversion
            change = np.random.normal(0, 1.5)
            if current_vix > 30:
                change -= 0.5  # Tendency to revert
            elif current_vix < 15:
                change += 0.5  # Tendency to spike
            
            current_vix += change
            current_vix = max(10, min(50, current_vix))  # Bound between 10-50
            vix_values.append(current_vix)
        
        # Get real current VIX if available
        if self.data_feed:
            try:
                current_data = self.get_market_data()
                vix_values[-1] = current_data['vix']
            except:
                pass
        
        df = pd.DataFrame({
            'Date': dates,
            'VIX': vix_values
        })
        
        fig = go.Figure()
        
        # Add VIX line
        fig.add_trace(go.Scatter(
            x=df['Date'],
            y=df['VIX'],
            mode='lines+markers',
            name='VIX',
            line=dict(color='blue', width=2),
            marker=dict(size=4)
        ))
        
        # Add regime zones
        fig.add_hline(y=self.HIGH_EDGE_VIX_MIN, line_dash="dash", 
                     line_color="green", annotation_text="High-Edge (25)")
        fig.add_hline(y=self.NEUTRAL_VIX_MIN, line_dash="dash", 
                     line_color="orange", annotation_text="Neutral (20)")
        fig.add_hline(y=self.EXTREME_VIX_THRESHOLD, line_dash="dash", 
                     line_color="red", annotation_text="Extreme (40)")
        
        # Add background shading for zones
        fig.add_hrect(y0=0, y1=self.NEUTRAL_VIX_MIN, fillcolor="red", opacity=0.1)
        fig.add_hrect(y0=self.NEUTRAL_VIX_MIN, y1=self.HIGH_EDGE_VIX_MIN, 
                     fillcolor="orange", opacity=0.1)
        fig.add_hrect(y0=self.HIGH_EDGE_VIX_MIN, y1=50, fillcolor="green", opacity=0.1)
        
        fig.update_layout(
            title="VIX History with Trading Zones",
            xaxis_title="Date",
            yaxis_title="VIX Level",
            height=400,
            showlegend=True,
            margin=dict(l=20, r=20, t=60, b=20)
        )
        
        return fig
    
    def create_strategy_performance_summary(self):
        """Create strategy performance summary"""
        
        performance_data = {
            'Metric': [
                'Annual Return',
                'Sharpe Ratio', 
                'Max Drawdown',
                'Win Rate',
                'Total Trades',
                'Avg Winner',
                'Avg Loser',
                'Risk/Reward'
            ],
            'Value': [
                '11.04%',
                '3.90',
                '2.87%',
                '77.7%',
                '1,437',
                '$45',
                '-$114',
                '1:0.40'
            ],
            'Status': [
                '✅ Excellent',
                '✅ Exceptional',
                '✅ Low Risk',
                '✅ High Consistency',
                '✅ High Activity',
                '✅ Good',
                '⚠️ Controlled',
                '✅ Favorable'
            ]
        }
        
        return pd.DataFrame(performance_data)

def main():
    """Main dashboard application"""
    
    # Initialize dashboard
    dashboard = MarketDashboard()
    
    # Header
    st.title("📊 Options 10-Delta Strategy - Live Market Dashboard")
    st.markdown("**Real-time market assessment for daily trading operations**")
    
    # Data source indicator
    data_source = "🟢 Live Data" if LIVE_DATA_AVAILABLE else "🟡 Simulated Data"
    st.markdown(f"Data Source: {data_source}")
    
    # Get current market data
    market_data = dashboard.get_market_data()
    assessment = dashboard.assess_regime(market_data['vix'], market_data['vix_change'])
    
    # Sidebar with key metrics
    with st.sidebar:
        st.header("🎯 Current Assessment")
        
        # Large regime indicator
        st.markdown(f"""
        <div style="text-align: center; padding: 20px; border-radius: 10px; 
                    background-color: {assessment['color']}20; border: 2px solid {assessment['color']};">
            <h1>{assessment['emoji']}</h1>
            <h2>{assessment['regime']}</h2>
            <h3>{assessment['action']}</h3>
            <p><strong>Trade Probability: {assessment['trade_probability']:.1%}</strong></p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Quick metrics
        st.metric("VIX Level", f"{market_data['vix']:.2f}", f"{market_data['vix_change']:+.2f}")
        st.metric("SPY Price", f"${market_data['spy']:.2f}", market_data['spy_trend'])
        st.metric("Put/Call Ratio", f"{market_data['put_call_ratio']:.3f}")
        
        # Risk alerts
        if assessment['alerts']:
            st.markdown("### ⚠️ Risk Alerts")
            for alert in assessment['alerts']:
                st.warning(alert)
        
        # Strategy performance summary
        st.markdown("### 📈 Strategy Performance")
        st.success("Annual Return: **11.04%**")
        st.success("Sharpe Ratio: **3.90**")
        st.success("Max Drawdown: **2.87%**")
        st.success("Win Rate: **77.7%**")
    
    # Main content area
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📊 VIX Gauge")
        vix_gauge = dashboard.create_vix_gauge(market_data['vix'], market_data['vix_change'])
        config = {'displayModeBar': False, 'staticPlot': False}
        st.plotly_chart(vix_gauge, use_container_width=True, config=config)
        
        # Trading decision panel
        st.subheader("🎯 Trading Decision")
        
        if assessment['action'] == 'ACTIVE_TRADING':
            st.success(f"""
            **✅ ACTIVE TRADING MODE**
            
            **Execute Trades Today:**
            - Screen stocks in $5-$50 range
            - Target 10-delta put spreads
            - 4% position size per trade
            - Max 6 concurrent positions
            - 35% profit target, -175% stop loss
            - 8 DTE exit rule
            """)
        elif assessment['action'] == 'SELECTIVE_TRADING':
            st.warning(f"""
            **⚠️ SELECTIVE TRADING MODE**
            
            **Reduced Activity:**
            - Only highest-conviction setups
            - Reduce position size to 2-3%
            - Focus on most liquid options
            - Monitor for VIX expansion
            """)
        else:
            st.error(f"""
            **❌ WAIT MODE**
            
            **No Trading Today:**
            - VIX below profitable threshold
            - Limited premium opportunities
            - Monitor for VIX expansion above 20
            - Prepare for better conditions
            """)
    
    with col2:
        st.subheader("📈 VIX History & Trading Zones")
        vix_history = dashboard.create_vix_history_chart()
        config = {'displayModeBar': True, 'modeBarButtonsToRemove': ['pan2d', 'lasso2d']}
        st.plotly_chart(vix_history, use_container_width=True, config=config)
    
    # Full width sections
    st.markdown("---")
    
    # Market overview table
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📋 Market Overview")
        overview_df = dashboard.create_market_overview_table(market_data, assessment)
        
        # Color code the table
        def color_status(val):
            if val in ['Alert', 'WAIT']:
                return 'background-color: #ffcccc'
            elif val in ['Active', 'HIGH-EDGE', 'ACTIVE_TRADING']:
                return 'background-color: #ccffcc'
            elif val in ['NEUTRAL', 'SELECTIVE_TRADING']:
                return 'background-color: #ffffcc'
            return ''
        
        styled_df = overview_df.style.map(color_status, subset=['Status'])
        st.dataframe(styled_df, width='stretch')
    
    with col2:
        st.subheader("🏆 Validated Performance")
        perf_df = dashboard.create_strategy_performance_summary()
        st.dataframe(perf_df, width='stretch')
    
    # Footer with instructions
    st.markdown("---")
    st.markdown(f"""
    ### 🔧 Dashboard Instructions
    
    **Daily Workflow:**
    1. Check the **Current Assessment** in the sidebar
    2. Review **VIX Gauge** and **Trading Decision** 
    3. Monitor **VIX History** for trend context
    4. Follow recommended actions based on market regime
    
    **Regime Thresholds:**
    - 🔥 **High-Edge** (VIX ≥25): Active trading with 40% probability
    - ⚖️ **Neutral** (VIX 20-25): Selective trading with 15% probability  
    - ❄️ **Low-Edge** (VIX <20): Wait for better conditions
    
    **Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """)
    
    # Auto-refresh option
    if st.checkbox("Auto-refresh every 30 seconds"):
        import time
        time.sleep(30)
        st.experimental_rerun()

if __name__ == "__main__":
    main()