#!/usr/bin/env python3
"""
Simplified backtest demo that imports modules directly
"""
import sys
import os
from datetime import date
import numpy as np

# Add the src directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
sys.path.insert(0, src_dir)

print("=== Options 10-Delta Strategy Backtest Demo ===")
print(f"Working directory: {current_dir}")
print(f"Python path includes: {src_dir}")

try:
    # Test basic imports
    print("\n1. Testing basic dependencies...")
    import numpy as np
    import pandas as pd  
    from scipy import stats
    print("✓ NumPy, Pandas, SciPy imported successfully")
    
    # Test our modules
    print("\n2. Testing custom modules...")
    
    # Import data models
    from data.models import Stock, OptionType, OptionContract, MarketData, MarketRegime
    print("✓ Data models imported")
    
    # Import Greeks engine
    from utils.greeks import BlackScholesCalculator, GreeksEngine
    print("✓ Greeks engine imported")
    
    # Test Black-Scholes calculation
    print("\n3. Testing Black-Scholes calculations...")
    bs = BlackScholesCalculator()
    
    # Test option pricing
    S = 100.0   # Stock price
    K = 90.0    # Strike (10-delta put should be around here)
    T = 30/365  # 30 days to expiry
    r = 0.05    # Risk-free rate
    sigma = 0.25 # 25% volatility
    
    put_price = bs.option_price(S, K, T, r, sigma, OptionType.PUT)
    put_delta = bs.delta(S, K, T, r, sigma, OptionType.PUT)
    
    print(f"✓ Put option pricing test:")
    print(f"  Stock: ${S}, Strike: ${K}")
    print(f"  Put Price: ${put_price:.3f}")
    print(f"  Put Delta: {put_delta:.3f}")
    
    # Import strategy components
    print("\n4. Testing strategy components...")
    from strategy.delta_ten_puts import DeltaTenStrategy, PutSpreadSelector
    from utils.market_regimes import MarketRegimeDetector
    print("✓ Strategy components imported")
    
    # Create basic strategy instance
    strategy = DeltaTenStrategy(initial_capital=50000)
    print(f"✓ Strategy initialized with ${strategy.portfolio.cash:,.0f}")
    
    # Test market regime detector
    detector = MarketRegimeDetector()
    test_market_data = MarketData(
        timestamp=pd.Timestamp.now(),
        vix=28.5,  # High VIX for testing
        spy_price=450.0,
        treasury_10y=0.045,
        regime=MarketRegime.HIGH_EDGE
    )
    
    should_trade, reason = detector.should_trade_today(test_market_data)
    print(f"✓ Market regime test - Should trade: {should_trade}")
    print(f"  Reason: {reason}")
    
    # Import backtest engine
    print("\n5. Testing backtest engine...")
    from backtest.engine import BacktestEngine, BacktestConfig
    print("✓ Backtest engine imported")
    
    # Create minimal backtest config
    config = BacktestConfig(
        start_date=date(2023, 1, 1),
        end_date=date(2023, 1, 31),  # Just one month for quick test
        initial_capital=50000
    )
    
    print(f"✓ Backtest config created:")
    print(f"  Period: {config.start_date} to {config.end_date}")
    print(f"  Capital: ${config.initial_capital:,.0f}")
    
    print("\n6. Running mini backtest...")
    engine = BacktestEngine(config)
    
    # Run a simplified version
    print("✓ Backtest engine created successfully")
    print("\n🎉 All components working! Ready for full backtest.")
    
    # Run the actual backtest
    print("\n7. Running full backtest...")
    results = engine.run_backtest()
    
    # Print results
    print("\n" + "="*60)
    print("BACKTEST RESULTS")
    print("="*60)
    print(f"Period: {results.config.start_date} to {results.config.end_date}")
    print(f"Total Return: {results.total_return:.2%}")
    print(f"Total Trades: {results.total_trades}")
    print(f"Win Rate: {results.win_rate:.1%}")
    if results.total_trades > 0:
        print(f"Avg Trade P&L: ${results.avg_trade_pnl:.2f}")
    print(f"Max Drawdown: {results.max_drawdown:.2%}")
    print("="*60)
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Check if all required packages are installed:")
    print("pip install numpy pandas scipy matplotlib")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\nDemo completed!")