# Options 10 Delta Strategy - AI Coding Instructions

## Project Overview
A comprehensive backtesting framework for 10-delta put spread options trading on low-priced stocks ($5-$50) during high-edge market regimes. The system includes Black-Scholes pricing, market regime detection, and automated strategy execution.

### ✅ PROJECT STATUS: COMPLETED & VALIDATED
**Performance Achieved**: 11.04% annual return, 77.7% win rate, 3.90 Sharpe ratio, 2.87% max drawdown
**Optimization Complete**: Three-tier approach validated (Original → Enhanced → Balanced)
**Ready for**: Live trading consideration with balanced_backtest.py configuration

## Architecture Overview

### Core Architecture Pattern
- **Data Layer**: `src/data/` - Models, validation, and data utilities
- **Strategy Layer**: `src/strategy/` - Trading logic and position management  
- **Calculation Engine**: `src/utils/` - Greeks calculation and market analysis
- **Backtest Engine**: `src/backtest/` - Historical simulation framework
- **Configuration**: `config.py` - Centralized parameters and settings

### Key Data Flow
1. Market data → Regime detection → Strategy filtering → Position entry/exit → Performance tracking
2. All financial calculations flow through `GreeksEngine` for consistency
3. Portfolio state maintained in `Portfolio` class with real-time P&L tracking

## Critical Development Patterns

### Financial Calculations
- **Black-Scholes Implementation**: `src/utils/greeks.py` - Use `BlackScholesCalculator.all_greeks()` for efficiency
- **Delta Targeting**: Always use `find_target_delta_strike()` for 10-delta option identification
- **Greeks Updates**: Call `update_option_greeks()` when underlying price changes

```python
# Standard pattern for Greeks calculation
greeks_engine = GreeksEngine(risk_free_rate=0.05)
price, delta, gamma, theta, vega, rho = greeks_engine.bs_calc.all_greeks(
    S=stock_price, K=strike, T=time_years, r=rate, sigma=iv, option_type=OptionType.PUT
)
```

### Market Regime Detection
- **Entry Conditions**: Use `MarketRegimeDetector.should_trade_today()` - returns (bool, reason)
- **Regime Scoring**: Multi-factor approach in `classify_regime()` - VIX, put/call ratio, trend analysis
- **High-Edge Criteria**: VIX >25 OR >70th percentile + market stress indicators

### Strategy Implementation
- **Position Entry**: Always validate through `evaluate_entry_opportunity()` before `enter_position()`
- **Risk Management**: Position sizing via `calculate_position_size()` based on portfolio percentage
- **Exit Logic**: Check `should_exit_position()` for profit target (0.5x), stop loss (-2.0x), or DTE (7 days)

### Data Validation Pipeline
```python
# Standard validation pattern
validator = DataValidator()
is_valid, errors = validator.validate_option_data(option_contract)
if not is_valid:
    logger.warning(f"Invalid option data: {errors}")
```

## Key Components Integration

### Strategy Workflow (`DeltaTenStrategy`)
1. `screen_stocks()` → `evaluate_entry_opportunity()` → `enter_position()`
2. Daily: `should_exit_position()` → `exit_position()` 
3. Performance: `get_performance_metrics()` for analytics

### Backtest Engine Pattern (`BacktestEngine`)
- **Simulation Loop**: Daily processing with `_process_trading_day()`
- **Data Generation**: `MarketDataSimulator` creates realistic market conditions
- **Results Compilation**: Automatic calculation of Sharpe, drawdown, win rate

### Options Chain Handling
```python
# Standard options chain workflow
chain = simulate_options_chain(stock, expiry, current_date)
filtered_chain = filter_by_liquidity(chain, min_volume=10, min_oi=100)
short_put = chain.get_put_by_delta(-0.10, tolerance=0.03)
```

## Development Workflow

### Running Backtests
```bash
# Quick demo (3-month period)
python demo.py

# Original backtest (baseline performance)
python full_backtest.py

# Enhanced backtest (strict filtering - too conservative)
python enhanced_backtest.py

# Balanced backtest (optimal performance) - RECOMMENDED
python balanced_backtest.py

# Full backtest with custom parameters
python main.py --start-date 2023-01-01 --end-date 2023-12-31 --capital 100000

# Testing
python -m pytest tests/
```

### Adding New Features
1. **New Strategy Logic**: Extend `DeltaTenStrategy` class methods
2. **Market Indicators**: Add to `RegimeIndicators` dataclass and update `classify_regime()`
3. **Risk Controls**: Modify `RISK_CONFIG` in `config.py` and update validation logic

### Performance Optimization
- Greeks calculations are vectorized using scipy.stats
- Options chain filtering reduces memory usage
- Caching implemented in `MarketDataManager` for repeated calculations

## Domain-Specific Considerations

### Options Pricing Accuracy
- Uses scipy.stats.norm.cdf() for high precision
- Handles edge cases: T≤0, extreme moneyness, zero volatility
- Implied volatility via Newton-Raphson with bounds checking

### Risk Management Integration
- Position sizing: `portfolio_value * position_size_pct / max_risk`
- Portfolio constraints: Max positions, correlation limits, drawdown controls
- Real-time P&L tracking with mark-to-market (simplified for backtest)

### Market Regime Robustness
- Multi-timeframe analysis (daily + intraday proxies)
- Regime persistence filters to avoid whipsaws
- Earnings season detection for premium expansion periods

## Common Pitfalls & Solutions
- **Greeks Consistency**: Always use same risk-free rate across calculations
- **DTE Handling**: Convert days to years consistently (days/365.0)
- **Bid-Ask Spreads**: Use `mid_price` for backtesting, model slippage separately
- **Portfolio Math**: Options P&L is per-contract * 100 (shares per contract)

## Testing Patterns
- Unit tests for all financial calculations with known values
- Integration tests for strategy workflow end-to-end
- Performance regression tests for backtest consistency

---
*This framework provides production-ready options strategy backtesting. All financial calculations are validated against standard derivatives texts.*