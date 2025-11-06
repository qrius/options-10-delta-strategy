"""
Data models for options trading and market data.
"""
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional, Dict, List
from enum import Enum


class OptionType(Enum):
    CALL = "CALL"
    PUT = "PUT"


class MarketRegime(Enum):
    HIGH_EDGE = "HIGH_EDGE"
    LOW_EDGE = "LOW_EDGE"
    NEUTRAL = "NEUTRAL"


@dataclass
class Stock:
    """Stock information"""
    symbol: str
    price: float
    volume: int
    market_cap: Optional[float] = None
    sector: Optional[str] = None
    
    def is_low_priced(self, min_price: float = 5.0, max_price: float = 50.0) -> bool:
        """Check if stock price is within target range for strategy"""
        return min_price <= self.price <= max_price


@dataclass
class OptionContract:
    """Individual option contract"""
    symbol: str
    underlying_symbol: str
    expiry: date
    strike: float
    option_type: OptionType
    price: float
    bid: float
    ask: float
    volume: int
    open_interest: int
    implied_volatility: float
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float
    
    @property
    def days_to_expiry(self) -> int:
        """Calculate days to expiry from today"""
        return (self.expiry - date.today()).days
    
    @property
    def mid_price(self) -> float:
        """Calculate mid price between bid and ask"""
        return (self.bid + self.ask) / 2
    
    def is_liquid(self, min_volume: int = 10, min_open_interest: int = 100) -> bool:
        """Check if option has sufficient liquidity"""
        return self.volume >= min_volume and self.open_interest >= min_open_interest


@dataclass
class OptionsChain:
    """Options chain for a specific underlying and expiry"""
    underlying_symbol: str
    underlying_price: float
    expiry: date
    puts: Dict[float, OptionContract]  # strike -> contract
    calls: Dict[float, OptionContract]  # strike -> contract
    
    def get_put_by_delta(self, target_delta: float, tolerance: float = 0.02) -> Optional[OptionContract]:
        """Find put contract closest to target delta"""
        best_match = None
        best_diff = float('inf')
        
        for put in self.puts.values():
            # Delta for puts is negative, we want absolute value close to target
            delta_diff = abs(abs(put.delta) - abs(target_delta))
            if delta_diff < best_diff and delta_diff <= tolerance:
                best_diff = delta_diff
                best_match = put
        
        return best_match
    
    def get_strikes_around_price(self, price: float, count: int = 10) -> List[float]:
        """Get strikes around a given price"""
        all_strikes = sorted(set(list(self.puts.keys()) + list(self.calls.keys())))
        # Find closest strike to price
        closest_idx = min(range(len(all_strikes)), 
                         key=lambda i: abs(all_strikes[i] - price))
        
        start_idx = max(0, closest_idx - count // 2)
        end_idx = min(len(all_strikes), closest_idx + count // 2 + 1)
        
        return all_strikes[start_idx:end_idx]


@dataclass
class MarketData:
    """Market data snapshot"""
    timestamp: datetime
    vix: float
    spy_price: float
    treasury_10y: float
    regime: MarketRegime
    
    def is_high_edge_regime(self) -> bool:
        """Determine if current market conditions represent high edge opportunity"""
        # High VIX typically indicates higher premiums and better edge
        # This is a simplified heuristic - can be enhanced with more sophisticated models
        return self.vix > 25.0 and self.regime == MarketRegime.HIGH_EDGE


@dataclass
class Trade:
    """Individual trade (can be part of a spread)"""
    contract: OptionContract
    quantity: int  # positive for long, negative for short
    entry_price: float
    entry_date: date
    exit_price: Optional[float] = None
    exit_date: Optional[date] = None
    
    @property
    def is_open(self) -> bool:
        return self.exit_date is None
    
    @property
    def pnl(self) -> float:
        """Calculate P&L for the trade"""
        if not self.is_open:
            return (self.exit_price - self.entry_price) * self.quantity * 100  # Options are per 100 shares
        return 0.0


@dataclass
class PutSpread:
    """Put spread position (short put + long put)"""
    short_put: Trade
    long_put: Trade
    entry_date: date
    exit_date: Optional[date] = None
    
    @property
    def is_open(self) -> bool:
        return self.exit_date is None
    
    @property
    def net_delta(self) -> float:
        """Calculate net delta of the spread"""
        return self.short_put.contract.delta + self.long_put.contract.delta
    
    @property
    def max_profit(self) -> float:
        """Maximum profit potential (credit received)"""
        return (self.short_put.entry_price - self.long_put.entry_price) * 100
    
    @property
    def max_loss(self) -> float:
        """Maximum loss potential"""
        strike_diff = self.short_put.contract.strike - self.long_put.contract.strike
        return (strike_diff * 100) - self.max_profit
    
    @property
    def current_pnl(self) -> float:
        """Current P&L of the spread"""
        if not self.is_open:
            return self.short_put.pnl + self.long_put.pnl
        
        # For open positions, would need current market prices
        return 0.0
    
    @property
    def days_held(self) -> int:
        """Days the position has been held"""
        end_date = self.exit_date if self.exit_date else date.today()
        return (end_date - self.entry_date).days


@dataclass
class Portfolio:
    """Portfolio containing multiple positions"""
    positions: List[PutSpread]
    cash: float = 100000.0  # Starting capital
    
    @property
    def open_positions(self) -> List[PutSpread]:
        return [pos for pos in self.positions if pos.is_open]
    
    @property
    def closed_positions(self) -> List[PutSpread]:
        return [pos for pos in self.positions if not pos.is_open]
    
    @property
    def total_pnl(self) -> float:
        """Total realized P&L from closed positions"""
        return sum(pos.current_pnl for pos in self.closed_positions)
    
    @property
    def unrealized_pnl(self) -> float:
        """Unrealized P&L from open positions"""
        return sum(pos.current_pnl for pos in self.open_positions)
    
    @property
    def total_value(self) -> float:
        """Total portfolio value"""
        return self.cash + self.total_pnl + self.unrealized_pnl
    
    def add_position(self, position: PutSpread):
        """Add a new position to the portfolio"""
        self.positions.append(position)
        # Reduce cash by margin requirement (simplified)
        margin_req = abs(position.max_loss)
        self.cash -= margin_req