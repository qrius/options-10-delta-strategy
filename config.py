"""
Configuration settings for the Options 10-Delta Strategy backtest.
"""

# Strategy Configuration
STRATEGY_CONFIG = {
    # Position management
    'max_positions': 10,
    'position_size_pct': 0.05,  # 5% of portfolio per trade
    'initial_capital': 100000.0,
    
    # Target Greeks
    'target_delta': -0.10,      # 10-delta puts
    'delta_tolerance': 0.03,    # +/- 3 delta tolerance
    
    # DTE parameters
    'min_dte': 7,               # Minimum days to expiry
    'max_dte': 40,              # Maximum days to expiry  
    'exit_dte': 7,              # Close at 7 DTE
    
    # Spread parameters
    'target_spread_width': 5.0, # $5 wide spreads
    'min_credit': 0.15,         # Minimum 15 cents credit
    'min_profit_ratio': 0.15,   # Min 15% return on risk
    
    # Exit rules
    'profit_target': 0.5,       # Exit at 50% of max profit
    'stop_loss': -2.0,          # Exit at -200% of credit (2x loss)
    
    # Stock screening
    'min_stock_price': 5.0,
    'max_stock_price': 50.0,
    'min_volume': 100000,       # Minimum daily volume
    'min_open_interest': 100,   # Minimum option OI
    'min_option_volume': 10,    # Minimum option volume
}

# Market Regime Configuration
REGIME_CONFIG = {
    # VIX thresholds
    'high_vix_threshold': 25.0,
    'vix_percentile_threshold': 70.0,
    
    # Market stress indicators
    'high_put_call_ratio': 1.0,
    'oversold_rsi': 30.0,
    'overbought_rsi': 70.0,
    
    # Term structure
    'contango_threshold': 1.05,
    
    # Lookback periods
    'vix_lookback_days': 252,
    'rsi_period': 14,
    'moving_avg_short': 20,
    'moving_avg_long': 50,
}

# Risk Management Configuration  
RISK_CONFIG = {
    # Portfolio limits
    'max_portfolio_risk': 0.20,    # Max 20% of portfolio at risk
    'max_single_position': 0.10,   # Max 10% in single position
    'max_correlation_exposure': 0.30, # Max 30% in correlated positions
    
    # Drawdown controls
    'max_drawdown_threshold': 0.15, # Stop trading at 15% drawdown
    'daily_loss_limit': 0.05,      # Max 5% daily loss
    
    # Margin requirements (simplified)
    'put_spread_margin_pct': 1.0,  # 100% of max loss as margin
}

# Backtest Configuration
BACKTEST_CONFIG = {
    # Transaction costs
    'commission_per_contract': 1.00,  # $1 per contract
    'slippage_bps': 5,                # 5 basis points slippage
    
    # Market data
    'risk_free_rate': 0.05,           # 5% risk-free rate
    
    # Simulation parameters
    'random_seed': 42,                # For reproducible results
    'trading_days_per_year': 252,
    
    # Performance calculations
    'benchmark_symbol': 'SPY',        # Benchmark for comparison
}

# Logging Configuration
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'filename': 'backtest.log',
    'file_mode': 'w',  # Overwrite log file each run
}

# Data Configuration
DATA_CONFIG = {
    # File paths
    'data_directory': 'data',
    'results_directory': 'results',
    'logs_directory': 'logs',
    
    # Cache settings
    'enable_cache': True,
    'cache_size_mb': 500,
    
    # Data validation
    'validate_data': True,
    'allow_stale_data_hours': 24,
}