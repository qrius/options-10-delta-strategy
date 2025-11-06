"""
Data handling utilities for options trading backtests.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, date, timedelta
import logging

from data.models import Stock, OptionContract, OptionsChain, MarketData, OptionType


class DataValidator:
    """Validate market data for quality and completeness"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def validate_stock_data(self, stock: Stock) -> Tuple[bool, List[str]]:
        """Validate stock data quality"""
        errors = []
        
        # Price validation
        if stock.price <= 0:
            errors.append("Stock price must be positive")
        elif stock.price < 1.0:
            errors.append("Stock price appears too low (penny stock)")
        elif stock.price > 1000.0:
            errors.append("Stock price appears too high")
        
        # Volume validation
        if stock.volume < 0:
            errors.append("Volume cannot be negative")
        elif stock.volume < 1000:
            errors.append("Volume appears too low for liquid trading")
        
        # Symbol validation
        if not stock.symbol or len(stock.symbol) > 10:
            errors.append("Invalid stock symbol")
        
        return len(errors) == 0, errors
    
    def validate_option_data(self, option: OptionContract) -> Tuple[bool, List[str]]:
        """Validate option contract data"""
        errors = []
        
        # Price validations
        if option.price < 0:
            errors.append("Option price cannot be negative")
        
        if option.bid < 0 or option.ask < 0:
            errors.append("Bid/ask prices cannot be negative")
        
        if option.bid > option.ask:
            errors.append("Bid price cannot exceed ask price")
        
        # Greeks validation
        if option.option_type == OptionType.CALL:
            if option.delta < 0 or option.delta > 1:
                errors.append(f"Call delta {option.delta} outside valid range [0,1]")
        else:  # PUT
            if option.delta > 0 or option.delta < -1:
                errors.append(f"Put delta {option.delta} outside valid range [-1,0]")
        
        if option.gamma < 0:
            errors.append(f"Gamma {option.gamma} cannot be negative")
        
        # Implied volatility
        if option.implied_volatility < 0 or option.implied_volatility > 5:
            errors.append(f"Implied volatility {option.implied_volatility} outside reasonable range")
        
        # Days to expiry
        if option.days_to_expiry < 0:
            errors.append("Days to expiry cannot be negative")
        
        return len(errors) == 0, errors
    
    def validate_options_chain(self, chain: OptionsChain) -> Tuple[bool, List[str]]:
        """Validate options chain data"""
        errors = []
        
        # Check for reasonable number of strikes
        if len(chain.puts) == 0 and len(chain.calls) == 0:
            errors.append("Options chain cannot be empty")
        
        # Validate strike ordering
        put_strikes = sorted(chain.puts.keys())
        call_strikes = sorted(chain.calls.keys())
        
        # Check for reasonable strike spacing
        if len(put_strikes) > 1:
            strike_diffs = np.diff(put_strikes)
            if np.any(strike_diffs <= 0):
                errors.append("Put strikes must be in ascending order")
        
        # Validate individual contracts
        for strike, contract in chain.puts.items():
            if contract.strike != strike:
                errors.append(f"Strike mismatch: key={strike}, contract={contract.strike}")
            
            is_valid, contract_errors = self.validate_option_data(contract)
            if not is_valid:
                errors.extend([f"Put {strike}: {err}" for err in contract_errors])
        
        return len(errors) == 0, errors


class StockScreener:
    """Screen stocks based on various criteria"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def apply_price_filter(self, stocks: List[Stock], 
                          min_price: float = 5.0, max_price: float = 50.0) -> List[Stock]:
        """Filter stocks by price range"""
        return [s for s in stocks if min_price <= s.price <= max_price]
    
    def apply_volume_filter(self, stocks: List[Stock], 
                           min_volume: int = 100000) -> List[Stock]:
        """Filter stocks by minimum volume"""
        return [s for s in stocks if s.volume >= min_volume]
    
    def apply_market_cap_filter(self, stocks: List[Stock],
                               min_market_cap: float = 1e9) -> List[Stock]:
        """Filter stocks by minimum market cap"""
        return [s for s in stocks if s.market_cap and s.market_cap >= min_market_cap]
    
    def apply_sector_filter(self, stocks: List[Stock], 
                           allowed_sectors: List[str]) -> List[Stock]:
        """Filter stocks by sector"""
        return [s for s in stocks if not s.sector or s.sector in allowed_sectors]
    
    def screen_stocks(self, stocks: List[Stock], 
                     criteria: Dict) -> List[Stock]:
        """Apply multiple screening criteria"""
        
        filtered = stocks.copy()
        
        # Apply price filter
        if 'min_price' in criteria or 'max_price' in criteria:
            min_price = criteria.get('min_price', 0)
            max_price = criteria.get('max_price', float('inf'))
            filtered = self.apply_price_filter(filtered, min_price, max_price)
        
        # Apply volume filter
        if 'min_volume' in criteria:
            filtered = self.apply_volume_filter(filtered, criteria['min_volume'])
        
        # Apply market cap filter
        if 'min_market_cap' in criteria:
            filtered = self.apply_market_cap_filter(filtered, criteria['min_market_cap'])
        
        # Apply sector filter
        if 'allowed_sectors' in criteria:
            filtered = self.apply_sector_filter(filtered, criteria['allowed_sectors'])
        
        self.logger.info(f"Screened {len(stocks)} stocks down to {len(filtered)}")
        return filtered


class OptionsChainFilter:
    """Filter and process options chains"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def filter_by_dte(self, chains: List[OptionsChain], 
                     min_dte: int = 7, max_dte: int = 60) -> List[OptionsChain]:
        """Filter chains by days to expiry"""
        filtered = []
        
        for chain in chains:
            dte = (chain.expiry - date.today()).days
            if min_dte <= dte <= max_dte:
                filtered.append(chain)
        
        return filtered
    
    def filter_by_liquidity(self, chain: OptionsChain,
                           min_volume: int = 10, 
                           min_open_interest: int = 100) -> OptionsChain:
        """Filter options by liquidity requirements"""
        
        filtered_puts = {}
        filtered_calls = {}
        
        for strike, option in chain.puts.items():
            if option.is_liquid(min_volume, min_open_interest):
                filtered_puts[strike] = option
        
        for strike, option in chain.calls.items():
            if option.is_liquid(min_volume, min_open_interest):
                filtered_calls[strike] = option
        
        return OptionsChain(
            underlying_symbol=chain.underlying_symbol,
            underlying_price=chain.underlying_price,
            expiry=chain.expiry,
            puts=filtered_puts,
            calls=filtered_calls
        )
    
    def filter_by_delta_range(self, chain: OptionsChain,
                             min_delta: float = 0.05, 
                             max_delta: float = 0.95) -> OptionsChain:
        """Filter options by delta range (absolute value)"""
        
        filtered_puts = {}
        filtered_calls = {}
        
        for strike, option in chain.puts.items():
            abs_delta = abs(option.delta)
            if min_delta <= abs_delta <= max_delta:
                filtered_puts[strike] = option
        
        for strike, option in chain.calls.items():
            if min_delta <= option.delta <= max_delta:
                filtered_calls[strike] = option
        
        return OptionsChain(
            underlying_symbol=chain.underlying_symbol,
            underlying_price=chain.underlying_price,
            expiry=chain.expiry,
            puts=filtered_puts,
            calls=filtered_calls
        )
    
    def get_otm_puts(self, chain: OptionsChain) -> Dict[float, OptionContract]:
        """Get out-of-the-money puts only"""
        return {k: v for k, v in chain.puts.items() if k < chain.underlying_price}
    
    def get_otm_calls(self, chain: OptionsChain) -> Dict[float, OptionContract]:
        """Get out-of-the-money calls only"""
        return {k: v for k, v in chain.calls.items() if k > chain.underlying_price}


class DataProcessor:
    """Process and transform market data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def calculate_technical_indicators(self, prices: List[float], 
                                     volumes: List[int]) -> Dict[str, float]:
        """Calculate basic technical indicators"""
        
        if len(prices) < 20:
            return {}
        
        price_array = np.array(prices)
        volume_array = np.array(volumes)
        
        indicators = {}
        
        # Simple Moving Averages
        indicators['sma_10'] = np.mean(price_array[-10:])
        indicators['sma_20'] = np.mean(price_array[-20:])
        
        # RSI
        if len(prices) >= 15:
            deltas = np.diff(price_array[-15:])
            gains = np.where(deltas > 0, deltas, 0)
            losses = np.where(deltas < 0, -deltas, 0)
            
            avg_gain = np.mean(gains)
            avg_loss = np.mean(losses)
            
            if avg_loss != 0:
                rs = avg_gain / avg_loss
                indicators['rsi'] = 100 - (100 / (1 + rs))
        
        # Volatility (20-day realized)
        if len(prices) >= 21:
            returns = np.diff(np.log(price_array[-21:]))
            indicators['realized_vol'] = np.std(returns) * np.sqrt(252)
        
        # Average volume
        indicators['avg_volume_10'] = np.mean(volume_array[-10:])
        
        return indicators
    
    def calculate_spread_metrics(self, short_put: OptionContract, 
                                long_put: OptionContract) -> Dict[str, float]:
        """Calculate metrics for a put spread"""
        
        credit = short_put.mid_price - long_put.mid_price
        width = short_put.strike - long_put.strike
        max_loss = width - credit
        
        metrics = {
            'credit': credit,
            'width': width,
            'max_profit': credit * 100,  # Per contract
            'max_loss': max_loss * 100,
            'profit_potential': credit / width if width > 0 else 0,
            'breakeven': short_put.strike - credit,
            'net_delta': short_put.delta + long_put.delta,
            'net_gamma': short_put.gamma + long_put.gamma,
            'net_theta': short_put.theta + long_put.theta,
            'net_vega': short_put.vega + long_put.vega
        }
        
        return metrics
    
    def rank_spread_opportunities(self, opportunities: List[Dict]) -> List[Dict]:
        """Rank spread opportunities by attractiveness"""
        
        if not opportunities:
            return []
        
        # Calculate composite score for each opportunity
        for opp in opportunities:
            metrics = opp.get('metrics', {})
            
            # Scoring factors
            profit_score = min(metrics.get('profit_potential', 0) * 10, 10)  # Cap at 10
            credit_score = min(metrics.get('credit', 0) * 2, 5)  # Favor higher credits
            delta_score = 10 - abs(metrics.get('net_delta', 0)) * 50  # Prefer lower net delta
            
            # Composite score
            opp['score'] = profit_score + credit_score + delta_score
        
        # Sort by score (descending)
        return sorted(opportunities, key=lambda x: x.get('score', 0), reverse=True)


class MarketDataManager:
    """Manage market data storage and retrieval"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.logger = logging.getLogger(__name__)
        
        # In-memory caches
        self.stock_cache = {}
        self.options_cache = {}
        self.market_data_cache = {}
    
    def cache_stock_data(self, symbol: str, date: date, stock: Stock):
        """Cache stock data"""
        key = f"{symbol}_{date}"
        self.stock_cache[key] = stock
    
    def get_cached_stock_data(self, symbol: str, date: date) -> Optional[Stock]:
        """Retrieve cached stock data"""
        key = f"{symbol}_{date}"
        return self.stock_cache.get(key)
    
    def cache_options_chain(self, symbol: str, expiry: date, 
                           date: date, chain: OptionsChain):
        """Cache options chain"""
        key = f"{symbol}_{expiry}_{date}"
        self.options_cache[key] = chain
    
    def get_cached_options_chain(self, symbol: str, expiry: date, 
                                date: date) -> Optional[OptionsChain]:
        """Retrieve cached options chain"""
        key = f"{symbol}_{expiry}_{date}"
        return self.options_cache.get(key)
    
    def save_backtest_results(self, results, filename: str):
        """Save backtest results to file"""
        try:
            # Convert results to DataFrame for easy analysis
            results_dict = {
                'total_return': results.total_return,
                'annualized_return': results.annualized_return,
                'sharpe_ratio': results.sharpe_ratio,
                'max_drawdown': results.max_drawdown,
                'win_rate': results.win_rate,
                'total_trades': results.total_trades,
                'avg_trade_pnl': results.avg_trade_pnl
            }
            
            # Save summary
            summary_df = pd.DataFrame([results_dict])
            summary_df.to_csv(f"{self.data_dir}/{filename}_summary.csv", index=False)
            
            # Save trade log
            if not results.trade_log.empty:
                results.trade_log.to_csv(f"{self.data_dir}/{filename}_trades.csv", index=False)
            
            # Save equity curve
            equity_df = pd.DataFrame({
                'date': results.equity_curve.index,
                'portfolio_value': results.equity_curve.values
            })
            equity_df.to_csv(f"{self.data_dir}/{filename}_equity.csv", index=False)
            
            self.logger.info(f"Results saved to {filename}")
            
        except Exception as e:
            self.logger.error(f"Error saving results: {e}")
    
    def clear_cache(self):
        """Clear all cached data"""
        self.stock_cache.clear()
        self.options_cache.clear()
        self.market_data_cache.clear()
        self.logger.info("Data cache cleared")