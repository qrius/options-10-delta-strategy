#!/bin/bash
# Stock Screener Runner for Options 10-Delta Strategy

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
PYTHON_PATH="$SCRIPT_DIR/.venv/bin/python"

echo "🔍 Options 10-Delta Strategy - Stock Screener"
echo "=============================================="

# Check if virtual environment exists
if [ ! -f "$PYTHON_PATH" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Run the appropriate screener based on argument
case "${1:-quick}" in
    "quick"|"test")
        echo "🚀 Running quick test screener..."
        "$PYTHON_PATH" "$SCRIPT_DIR/quick_screener_test.py"
        ;;
    "fast"|"daily")
        echo "⚡ Running improved fast screener..."
        "$PYTHON_PATH" "$SCRIPT_DIR/improved_fast_screener.py"
        ;;
    "original")
        echo "🔄 Running original fast screener..."
        "$PYTHON_PATH" "$SCRIPT_DIR/fast_daily_screener.py"
        ;;
    "full"|"complete")
        echo "🔄 Running full screener (may take several minutes)..."
        "$PYTHON_PATH" "$SCRIPT_DIR/daily_stock_screener.py"
        ;;
    "web"|"interactive")
        echo "🌐 Starting interactive web screener..."
        "$PYTHON_PATH" -m streamlit run "$SCRIPT_DIR/interactive_stock_screener.py"
        ;;
    *)
        echo "Usage: $0 [quick|fast|original|full|web]"
        echo ""
        echo "Options:"
        echo "  quick     - Quick test with 5 stocks (default)"
        echo "  fast      - Improved fast screener (RECOMMENDED)"  
        echo "  original  - Original screener with issues"
        echo "  full      - Complete screener (80 stocks)"
        echo "  web       - Interactive web dashboard"
        echo ""
        echo "Examples:"
        echo "  $0              # Quick test"
        echo "  $0 fast         # Daily screening (recommended)"
        echo "  $0 web          # Web interface"
        ;;
esac