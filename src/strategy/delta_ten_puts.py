"""
10-Delta Put Spread Strategy Implementation
"""
import math
from typing import List, Optional, Tuple, Dict
from datetime import date, timedelta
import logging

from data.models import (
    Stock, OptionContract, OptionsChain, Trade, PutSpread, 
    Portfolio, OptionType, MarketData
)
from utils.greeks import GreeksEngine
from utils.market_regimes import MarketRegimeDetector


class PutSpreadSelector:
    """Select optimal 10-delta put spreads"""
    
    def __init__(self, greeks_engine: GreeksEngine):
        self.greeks_engine = greeks_engine
        self.logger = logging.getLogger(__name__)
    
    def find_10_delta_put_spread(self, 
                                options_chain: OptionsChain,
                                target_delta: float = -0.10,
                                max_dte: int = 40,
                                min_dte: int = 7,
                                target_width: float = 5.0) -> Optional[Tuple[OptionContract, OptionContract]]:
        """
        Find optimal 10-delta put spread
        
        Args:
            options_chain: Available options for the underlying
            target_delta: Target delta for short put (e.g., -0.10)
            max_dte: Maximum days to expiration
            min_dte: Minimum days to expiration  
            target_width: Target strike width for spread
            
        Returns:
            (short_put, long_put) or None if no suitable spread found
        """
        
        # Filter by DTE
        if not (min_dte <= options_chain.expiry.days <= max_dte):
            return None
        
        # Find 10-delta put (short leg)
        short_put = options_chain.get_put_by_delta(target_delta, tolerance=0.03)
        if not short_put:
            self.logger.debug(f"No 10-delta put found for {options_chain.underlying_symbol}")
            return None
        
        # Check liquidity of short put
        if not short_put.is_liquid(min_volume=5, min_open_interest=50):
            self.logger.debug(f"Short put not liquid enough: {short_put.symbol}")
            return None
        
        # Find long put (protection)
        # Target strike is target_width below short put
        target_long_strike = short_put.strike - target_width
        
        # Find closest available strike
        available_strikes = sorted(options_chain.puts.keys())
        long_strike = min(available_strikes, 
                         key=lambda x: abs(x - target_long_strike))
        
        if long_strike not in options_chain.puts:
            return None
        
        long_put = options_chain.puts[long_strike]
        
        # Check liquidity of long put
        if not long_put.is_liquid(min_volume=1, min_open_interest=10):
            self.logger.debug(f"Long put not liquid enough: {long_put.symbol}")
            return None
        
        # Validate spread
        if not self._validate_spread(short_put, long_put):
            return None
        
        return short_put, long_put
    
    def _validate_spread(self, short_put: OptionContract, long_put: OptionContract) -> bool:
        """Validate put spread meets criteria"""
        
        # Strike order check
        if short_put.strike <= long_put.strike:
            self.logger.debug("Invalid strike order for put spread")
            return False
        
        # Width check (reasonable spread width)
        width = short_put.strike - long_put.strike
        if width < 1.0 or width > 20.0:
            self.logger.debug(f"Spread width {width} outside acceptable range")
            return False
        
        # Credit check (should collect premium)
        credit = short_put.mid_price - long_put.mid_price
        if credit <= 0:
            self.logger.debug("Spread would result in debit, not credit")
            return False
        
        # Risk/reward check
        max_risk = width - credit
        if credit / max_risk < 0.15:  # Minimum 15% return on risk
            self.logger.debug(f"Risk/reward too low: {credit/max_risk:.2%}")
            return False
        
        return True


class DeltaTenStrategy:
    """Main 10-Delta Put Spread Strategy"""
    
    def __init__(self, 
                 initial_capital: float = 100000.0,
                 max_positions: int = 10,
                 position_size_pct: float = 0.05,
                 profit_target: float = 0.5,
                 stop_loss: float = -2.0,
                 dte_exit: int = 7):
        """
        Initialize the strategy
        
        Args:
            initial_capital: Starting portfolio value
            max_positions: Maximum number of open positions
            position_size_pct: Percentage of portfolio to risk per trade
            profit_target: Profit target as multiple of credit received
            stop_loss: Stop loss as multiple of credit received
            dte_exit: Close position when DTE reaches this level
        """
        self.portfolio = Portfolio(positions=[], cash=initial_capital)
        self.max_positions = max_positions
        self.position_size_pct = position_size_pct
        self.profit_target = profit_target
        self.stop_loss = stop_loss
        self.dte_exit = dte_exit
        
        self.greeks_engine = GreeksEngine()
        self.regime_detector = MarketRegimeDetector()
        self.spread_selector = PutSpreadSelector(self.greeks_engine)
        
        self.logger = logging.getLogger(__name__)
    
    def screen_stocks(self, stocks: List[Stock]) -> List[Stock]:
        """Screen stocks for strategy criteria"""
        screened = []
        
        for stock in stocks:
            # Price range check
            if not stock.is_low_priced(min_price=5.0, max_price=50.0):
                continue
            
            # Volume check (proxy for liquidity)
            if stock.volume < 100000:  # Minimum daily volume
                continue
            
            # Additional screens could include:
            # - Market cap minimum
            # - Sector restrictions  
            # - Technical indicators
            
            screened.append(stock)
        
        return screened
    
    def calculate_position_size(self, spread_risk: float) -> int:
        """Calculate position size based on risk management"""
        
        # Risk per trade
        risk_per_trade = self.portfolio.total_value * self.position_size_pct
        
        # Number of contracts
        contracts = int(risk_per_trade / spread_risk)
        
        # Minimum of 1 contract
        return max(1, contracts)
    
    def evaluate_entry_opportunity(self, 
                                  stock: Stock,
                                  options_chain: OptionsChain,
                                  market_data: MarketData) -> Optional[Dict]:
        """
        Evaluate if we should enter a position
        
        Returns:
            Dictionary with trade details if opportunity exists, None otherwise
        """
        
        # Check market regime
        should_trade, regime_reason = self.regime_detector.should_trade_today(market_data)
        if not should_trade:
            self.logger.debug(f"Market regime not favorable: {regime_reason}")
            return None
        
        # Check portfolio constraints
        if len(self.portfolio.open_positions) >= self.max_positions:
            self.logger.debug("Maximum positions reached")
            return None
        
        # Find spread
        spread_legs = self.spread_selector.find_10_delta_put_spread(options_chain)
        if not spread_legs:
            return None
        
        short_put, long_put = spread_legs
        
        # Calculate trade metrics
        credit = short_put.mid_price - long_put.mid_price
        width = short_put.strike - long_put.strike
        max_risk = width - credit
        
        # Position sizing
        position_size = self.calculate_position_size(max_risk * 100)  # Options are per 100 shares
        
        return {
            'stock': stock,
            'short_put': short_put,
            'long_put': long_put,
            'credit': credit,
            'max_risk': max_risk,
            'position_size': position_size,
            'regime_reason': regime_reason
        }
    
    def enter_position(self, opportunity: Dict, entry_date: date) -> Optional[PutSpread]:
        """Enter a new put spread position"""
        
        try:
            # Create trades
            short_trade = Trade(
                contract=opportunity['short_put'],
                quantity=-opportunity['position_size'],  # Short position
                entry_price=opportunity['short_put'].mid_price,
                entry_date=entry_date
            )
            
            long_trade = Trade(
                contract=opportunity['long_put'], 
                quantity=opportunity['position_size'],   # Long position
                entry_price=opportunity['long_put'].mid_price,
                entry_date=entry_date
            )
            
            # Create spread
            spread = PutSpread(
                short_put=short_trade,
                long_put=long_trade,
                entry_date=entry_date
            )
            
            # Add to portfolio
            self.portfolio.add_position(spread)
            
            self.logger.info(f"Entered {opportunity['stock'].symbol} put spread: "
                           f"{opportunity['short_put'].strike}/{opportunity['long_put'].strike} "
                           f"for ${opportunity['credit']:.2f} credit")
            
            return spread
            
        except Exception as e:
            self.logger.error(f"Error entering position: {e}")
            return None
    
    def should_exit_position(self, position: PutSpread, current_date: date,
                            current_short_price: float, current_long_price: float) -> Tuple[bool, str]:
        """
        Determine if position should be closed
        
        Args:
            position: The put spread position
            current_date: Current market date
            current_short_price: Current market price of short put
            current_long_price: Current market price of long put
            
        Returns:
            (should_exit, reason)
        """
        
        # DTE check
        dte = (position.short_put.contract.expiry - current_date).days
        if dte <= self.dte_exit:
            return True, f"DTE reached exit threshold ({dte} days)"
        
        # P&L check
        entry_credit = position.short_put.entry_price - position.long_put.entry_price
        current_cost = current_short_price - current_long_price
        current_pnl = entry_credit - current_cost
        
        # Profit target
        profit_threshold = entry_credit * self.profit_target
        if current_pnl >= profit_threshold:
            return True, f"Profit target reached: ${current_pnl:.2f}"
        
        # Stop loss
        loss_threshold = entry_credit * abs(self.stop_loss)  # Make positive for comparison
        if current_pnl <= -loss_threshold:
            return True, f"Stop loss triggered: ${current_pnl:.2f}"
        
        return False, "Hold position"
    
    def exit_position(self, position: PutSpread, exit_date: date,
                     exit_short_price: float, exit_long_price: float) -> float:
        """
        Exit a position and calculate final P&L
        
        Returns:
            Realized P&L
        """
        
        # Update exit information
        position.exit_date = exit_date
        position.short_put.exit_date = exit_date
        position.short_put.exit_price = exit_short_price
        position.long_put.exit_date = exit_date
        position.long_put.exit_price = exit_long_price
        
        # Calculate P&L
        pnl = position.current_pnl
        
        # Return cash to portfolio (simplified)
        self.portfolio.cash += abs(position.max_loss)  # Return margin
        
        self.logger.info(f"Exited position with P&L: ${pnl:.2f}")
        
        return pnl
    
    def get_performance_metrics(self) -> Dict:
        """Calculate strategy performance metrics"""
        
        closed_positions = self.portfolio.closed_positions
        
        if not closed_positions:
            return {
                'total_trades': 0,
                'win_rate': 0.0,
                'avg_winner': 0.0,
                'avg_loser': 0.0,
                'total_pnl': 0.0,
                'return_pct': 0.0
            }
        
        # Basic metrics
        total_trades = len(closed_positions)
        winning_trades = [p for p in closed_positions if p.current_pnl > 0]
        losing_trades = [p for p in closed_positions if p.current_pnl <= 0]
        
        win_rate = len(winning_trades) / total_trades
        avg_winner = sum(p.current_pnl for p in winning_trades) / len(winning_trades) if winning_trades else 0
        avg_loser = sum(p.current_pnl for p in losing_trades) / len(losing_trades) if losing_trades else 0
        
        total_pnl = self.portfolio.total_pnl
        return_pct = total_pnl / 100000.0  # Assuming $100k starting capital
        
        return {
            'total_trades': total_trades,
            'win_rate': win_rate,
            'avg_winner': avg_winner,
            'avg_loser': avg_loser,
            'total_pnl': total_pnl,
            'return_pct': return_pct,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades)
        }