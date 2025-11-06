#!/bin/bash
# Launch Options 10-Delta Strategy Market Dashboard

echo "🚀 Starting Options 10-Delta Strategy Visual Dashboard..."
echo "📊 Real-time market assessment for daily operations"
echo ""

# Check if streamlit is installed
if ! command -v streamlit &> /dev/null; then
    echo "❌ Streamlit not found. Installing..."
    pip install streamlit plotly
fi

# Launch the dashboard
echo "🌐 Opening dashboard in your browser..."
echo "📍 Dashboard will be available at: http://localhost:8501"
echo ""
echo "💡 Tips:"
echo "   • Dashboard will auto-refresh market data"
echo "   • Check the sidebar for current trading recommendations"
echo "   • VIX gauge shows real-time regime assessment"
echo "   • Green = Active Trading | Orange = Selective | Red = Wait"
echo ""

# Start streamlit
streamlit run market_dashboard.py --server.port 8501 --server.headless false