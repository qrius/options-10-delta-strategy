"""
Backtest Engine for Options Trading Strategies
"""
import random
import math
from typing import Dict, List, Optional, Tuple, Callable
from datetime import datetime, date, timedelta
import logging
from dataclasses import dataclass

from data.models import Stock, OptionsChain, MarketData, OptionContract, OptionType
from strategy.delta_ten_puts import DeltaTenStrategy
from utils.greeks import GreeksEngine


@dataclass
class BacktestConfig:
    """Configuration for backtest parameters"""
    start_date: date
    end_date: date
    initial_capital: float = 100000.0
    commission_per_contract: float = 1.0
    slippage_bps: int = 5  # Basis points
    
    # Strategy specific
    max_positions: int = 10
    position_size_pct: float = 0.05
    profit_target: float = 0.5
    stop_loss: float = -2.0
    dte_exit: int = 7
    
    # Market data
    risk_free_rate: float = 0.05


@dataclass 
class BacktestResults:
    """Results from a backtest run"""
    config: BacktestConfig
    total_return: float
    annualized_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    avg_trade_pnl: float
    daily_returns: pd.Series
    equity_curve: pd.Series
    trade_log: pd.DataFrame
    performance_metrics: Dict


class MarketDataSimulator:
    """Simulate market data for backtesting"""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.greeks_engine = GreeksEngine(risk_free_rate=config.risk_free_rate)
    
    def generate_stock_universe(self, num_stocks: int = 50) -> List[str]:
        """Generate a universe of low-priced stocks for testing"""
        # In a real implementation, this would load from a database
        # For now, create a representative list
        return [
            'SIRI', 'F', 'GE', 'PFE', 'BAC', 'WFC', 'C', 'T', 'VZ', 'INTC',
            'CSCO', 'KO', 'PG', 'JNJ', 'XOM', 'CVX', 'MRK', 'WMT', 'HD', 'DIS',
            'MSFT', 'AAPL', 'AMZN', 'GOOGL', 'TSLA', 'NVDA', 'META', 'NFLX', 'CRM', 'ADBE',
            'AMD', 'PYPL', 'UBER', 'LYFT', 'SNAP', 'TWTR', 'SQ', 'ROKU', 'ZOOM', 'PTON',
            'AMC', 'GME', 'BB', 'NOK', 'PLTR', 'WISH', 'CLOV', 'SOFI', 'SPCE', 'COIN'
        ][:num_stocks]
    
    def simulate_stock_data(self, symbol: str, current_date: date) -> Optional[Stock]:
        """Simulate stock data for a given symbol and date"""
        
        # Simplified simulation - in practice would use historical data
        np.random.seed(hash(symbol + str(current_date)) % 2**31)
        
        # Base prices for different stocks (simplified)
        base_prices = {
            'SIRI': 6.5, 'F': 12.5, 'GE': 8.5, 'PFE': 45.0, 'BAC': 35.0,
            'WFC': 42.0, 'C': 48.0, 'T': 22.0, 'VZ': 38.0, 'INTC': 28.0
        }
        
        base_price = base_prices.get(symbol, 25.0)  # Default to $25
        
        # Add some random walk
        price_multiplier = 1.0 + np.random.normal(0, 0.1)
        price = max(5.0, min(50.0, base_price * price_multiplier))  # Keep in range
        
        volume = int(np.random.lognormal(12, 1))  # Log-normal distribution for volume
        
        return Stock(
            symbol=symbol,
            price=price,
            volume=volume,
            market_cap=price * 1e6 * (1 + np.random.normal(0, 0.5)),  # Rough market cap
            sector='Technology'  # Simplified
        )
    
    def simulate_market_data(self, current_date: date) -> MarketData:
        """Simulate market-wide data"""
        
        np.random.seed(hash(str(current_date)) % 2**31)
        
        # VIX simulation (mean-reverting with jumps)
        base_vix = 20.0
        vix = base_vix + np.random.normal(0, 5) + (np.random.exponential(2) if np.random.random() < 0.1 else 0)
        vix = max(10.0, min(vix, 80.0))
        
        # SPY price (simplified random walk)
        spy_base = 400.0
        spy_price = spy_base + np.random.normal(0, 20)
        
        # Treasury rate
        treasury_10y = 0.03 + np.random.normal(0, 0.01)
        treasury_10y = max(0.01, min(treasury_10y, 0.08))
        
        # Simple regime classification
        from ..data.models import MarketRegime
        if vix > 30:
            regime = MarketRegime.HIGH_EDGE
        elif vix < 15:
            regime = MarketRegime.LOW_EDGE
        else:
            regime = MarketRegime.NEUTRAL
        
        return MarketData(
            timestamp=datetime.combine(current_date, datetime.min.time()),
            vix=vix,
            spy_price=spy_price,
            treasury_10y=treasury_10y,
            regime=regime
        )
    
    def simulate_options_chain(self, stock: Stock, expiry: date, 
                              current_date: date) -> Optional[OptionsChain]:
        """Simulate options chain for a stock"""
        
        dte = (expiry - current_date).days
        if dte <= 0 or dte > 60:  # Only generate chains for reasonable DTE
            return None
        
        np.random.seed(hash(stock.symbol + str(expiry) + str(current_date)) % 2**31)
        
        # Calculate implied volatility (higher for shorter DTE and stressed markets)
        base_iv = 0.3 + np.random.normal(0, 0.1)
        base_iv = max(0.15, min(base_iv, 1.0))
        
        # Generate strike range
        price = stock.price
        strike_increment = 0.5 if price < 20 else (1.0 if price < 50 else 2.5)
        
        strikes = []
        strike = round((price * 0.7) / strike_increment) * strike_increment
        while strike <= price * 1.3:
            strikes.append(strike)
            strike += strike_increment
        
        puts = {}
        calls = {}
        
        T = dte / 365.0  # Convert to years
        
        for strike in strikes:
            # Adjust IV by moneyness
            moneyness = strike / price
            iv_adjustment = 0.1 * abs(moneyness - 1.0)  # Volatility smile
            strike_iv = base_iv + iv_adjustment
            
            # Calculate theoretical prices and Greeks
            put_price, put_delta, put_gamma, put_theta, put_vega, put_rho = \
                self.greeks_engine.bs_calc.all_greeks(price, strike, T, 0.05, strike_iv, OptionType.PUT)
            
            call_price, call_delta, call_gamma, call_theta, call_vega, call_rho = \
                self.greeks_engine.bs_calc.all_greeks(price, strike, T, 0.05, strike_iv, OptionType.CALL)
            
            # Add bid-ask spread
            spread_pct = 0.02 + 0.03 * abs(moneyness - 1.0)  # Wider spreads for OTM
            
            # Put contract
            put_mid = max(0.01, put_price)
            put_spread = put_mid * spread_pct
            put_bid = max(0.01, put_mid - put_spread/2)
            put_ask = put_mid + put_spread/2
            
            puts[strike] = OptionContract(
                symbol=f"{stock.symbol}_{expiry.strftime('%y%m%d')}P{strike:g}",
                underlying_symbol=stock.symbol,
                expiry=expiry,
                strike=strike,
                option_type=OptionType.PUT,
                price=put_mid,
                bid=put_bid,
                ask=put_ask,
                volume=max(1, int(np.random.exponential(10))),
                open_interest=max(10, int(np.random.exponential(100))),
                implied_volatility=strike_iv,
                delta=put_delta,
                gamma=put_gamma,
                theta=put_theta,
                vega=put_vega,
                rho=put_rho
            )
            
            # Call contract (for completeness)
            call_mid = max(0.01, call_price)
            call_spread = call_mid * spread_pct
            call_bid = max(0.01, call_mid - call_spread/2)
            call_ask = call_mid + call_spread/2
            
            calls[strike] = OptionContract(
                symbol=f"{stock.symbol}_{expiry.strftime('%y%m%d')}C{strike:g}",
                underlying_symbol=stock.symbol,
                expiry=expiry,
                strike=strike,
                option_type=OptionType.CALL,
                price=call_mid,
                bid=call_bid,
                ask=call_ask,
                volume=max(1, int(np.random.exponential(10))),
                open_interest=max(10, int(np.random.exponential(100))),
                implied_volatility=strike_iv,
                delta=call_delta,
                gamma=call_gamma,
                theta=call_theta,
                vega=call_vega,
                rho=call_rho
            )
        
        return OptionsChain(
            underlying_symbol=stock.symbol,
            underlying_price=price,
            expiry=expiry,
            puts=puts,
            calls=calls
        )


class BacktestEngine:
    """Main backtesting engine"""
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.data_simulator = MarketDataSimulator(config)
        self.logger = logging.getLogger(__name__)
        
        # Results tracking
        self.daily_pnl = []
        self.daily_dates = []
        self.trade_log = []
        
    def run_backtest(self) -> BacktestResults:
        """Execute the backtest"""
        
        self.logger.info(f"Starting backtest from {self.config.start_date} to {self.config.end_date}")
        
        # Initialize strategy
        strategy = DeltaTenStrategy(
            initial_capital=self.config.initial_capital,
            max_positions=self.config.max_positions,
            position_size_pct=self.config.position_size_pct,
            profit_target=self.config.profit_target,
            stop_loss=self.config.stop_loss,
            dte_exit=self.config.dte_exit
        )
        
        # Generate stock universe
        stock_universe = self.data_simulator.generate_stock_universe()
        
        # Main backtest loop
        current_date = self.config.start_date
        
        while current_date <= self.config.end_date:
            
            if current_date.weekday() < 5:  # Trading days only
                self._process_trading_day(strategy, stock_universe, current_date)
            
            current_date += timedelta(days=1)
        
        # Compile results
        return self._compile_results(strategy)
    
    def _process_trading_day(self, strategy: DeltaTenStrategy, 
                           stock_universe: List[str], current_date: date):
        """Process a single trading day"""
        
        # Get market data
        market_data = self.data_simulator.simulate_market_data(current_date)
        
        # Check for position exits first
        self._check_exits(strategy, current_date)
        
        # Look for new opportunities
        self._check_entries(strategy, stock_universe, market_data, current_date)
        
        # Record daily P&L
        daily_pnl = strategy.portfolio.total_value - self.config.initial_capital
        self.daily_pnl.append(daily_pnl)
        self.daily_dates.append(current_date)
        
        if len(self.daily_pnl) % 50 == 0:  # Log progress
            self.logger.info(f"Date: {current_date}, Portfolio Value: ${strategy.portfolio.total_value:,.2f}, "
                           f"Open Positions: {len(strategy.portfolio.open_positions)}")
    
    def _check_exits(self, strategy: DeltaTenStrategy, current_date: date):
        """Check if any open positions should be closed"""
        
        positions_to_exit = []
        
        for position in strategy.portfolio.open_positions:
            
            # Simulate current option prices (simplified)
            current_short_price = max(0.01, position.short_put.entry_price * (0.8 + 0.4 * np.random.random()))
            current_long_price = max(0.01, position.long_put.entry_price * (0.8 + 0.4 * np.random.random()))
            
            should_exit, reason = strategy.should_exit_position(
                position, current_date, current_short_price, current_long_price
            )
            
            if should_exit:
                pnl = strategy.exit_position(position, current_date, 
                                           current_short_price, current_long_price)
                
                # Log trade
                self.trade_log.append({
                    'symbol': position.short_put.contract.underlying_symbol,
                    'entry_date': position.entry_date,
                    'exit_date': current_date,
                    'days_held': position.days_held,
                    'entry_credit': position.max_profit / 100,  # Convert back to per-share
                    'pnl': pnl,
                    'exit_reason': reason
                })
    
    def _check_entries(self, strategy: DeltaTenStrategy, stock_universe: List[str],
                      market_data: MarketData, current_date: date):
        """Look for new position entry opportunities"""
        
        # Limit checks per day to avoid over-trading
        max_checks = min(10, len(stock_universe))
        stocks_to_check = np.random.choice(stock_universe, max_checks, replace=False)
        
        for symbol in stocks_to_check:
            
            # Generate stock data
            stock = self.data_simulator.simulate_stock_data(symbol, current_date)
            if not stock:
                continue
            
            # Screen stock
            if not strategy.screen_stocks([stock]):
                continue
            
            # Generate options chain for next month expiry (simplified)
            expiry_date = current_date + timedelta(days=30)  # Approximate monthly expiry
            options_chain = self.data_simulator.simulate_options_chain(stock, expiry_date, current_date)
            if not options_chain:
                continue
            
            # Evaluate opportunity
            opportunity = strategy.evaluate_entry_opportunity(stock, options_chain, market_data)
            if not opportunity:
                continue
            
            # Enter position
            position = strategy.enter_position(opportunity, current_date)
            if position:
                self.logger.debug(f"Entered position in {symbol}")
                break  # Only one new position per day
    
    def _compile_results(self, strategy: DeltaTenStrategy) -> BacktestResults:
        """Compile final backtest results"""
        
        # Performance metrics from strategy
        perf_metrics = strategy.get_performance_metrics()
        
        # Calculate additional metrics
        daily_returns = pd.Series(self.daily_pnl, index=self.daily_dates).pct_change().dropna()
        equity_curve = pd.Series(self.daily_pnl, index=self.daily_dates)
        
        # Total return
        total_return = (strategy.portfolio.total_value / self.config.initial_capital) - 1
        
        # Annualized return
        days_elapsed = (self.config.end_date - self.config.start_date).days
        years_elapsed = days_elapsed / 365.25
        annualized_return = (1 + total_return) ** (1/years_elapsed) - 1 if years_elapsed > 0 else 0
        
        # Sharpe ratio
        if len(daily_returns) > 1 and daily_returns.std() > 0:
            sharpe_ratio = daily_returns.mean() / daily_returns.std() * np.sqrt(252)
        else:
            sharpe_ratio = 0.0
        
        # Max drawdown
        cumulative_returns = (1 + daily_returns).cumprod()
        rolling_max = cumulative_returns.expanding().max()
        drawdown = (cumulative_returns - rolling_max) / rolling_max
        max_drawdown = drawdown.min()
        
        # Create trade log DataFrame
        trade_df = pd.DataFrame(self.trade_log) if self.trade_log else pd.DataFrame()
        
        return BacktestResults(
            config=self.config,
            total_return=total_return,
            annualized_return=annualized_return,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=perf_metrics.get('win_rate', 0.0),
            total_trades=perf_metrics.get('total_trades', 0),
            avg_trade_pnl=perf_metrics.get('total_pnl', 0) / max(1, perf_metrics.get('total_trades', 1)),
            daily_returns=daily_returns,
            equity_curve=equity_curve,
            trade_log=trade_df,
            performance_metrics=perf_metrics
        )
    
    def print_results(self, results: BacktestResults):
        """Print formatted backtest results"""
        
        print("="*60)
        print("BACKTEST RESULTS")
        print("="*60)
        print(f"Period: {results.config.start_date} to {results.config.end_date}")
        print(f"Initial Capital: ${results.config.initial_capital:,.0f}")
        print()
        
        print("PERFORMANCE METRICS")
        print("-"*30)
        print(f"Total Return: {results.total_return:.2%}")
        print(f"Annualized Return: {results.annualized_return:.2%}")
        print(f"Sharpe Ratio: {results.sharpe_ratio:.2f}")
        print(f"Max Drawdown: {results.max_drawdown:.2%}")
        print()
        
        print("TRADE STATISTICS")
        print("-"*30)
        print(f"Total Trades: {results.total_trades}")
        print(f"Win Rate: {results.win_rate:.1%}")
        print(f"Average Trade P&L: ${results.avg_trade_pnl:.2f}")
        
        if len(results.trade_log) > 0:
            winning_trades = results.trade_log[results.trade_log['pnl'] > 0]
            losing_trades = results.trade_log[results.trade_log['pnl'] <= 0]
            
            if len(winning_trades) > 0:
                print(f"Average Winner: ${winning_trades['pnl'].mean():.2f}")
            if len(losing_trades) > 0:
                print(f"Average Loser: ${losing_trades['pnl'].mean():.2f}")
        
        print("="*60)