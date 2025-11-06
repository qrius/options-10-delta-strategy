"""
Test basic functionality of the backtest engine
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import pytest
from datetime import date
from src.data.models import Stock, OptionContract, OptionType
from src.utils.greeks import BlackScholesCalculator

class TestBlackScholes:
    """Test Black-Scholes calculations"""
    
    def test_call_option_pricing(self):
        """Test call option pricing"""
        S = 100  # Stock price
        K = 100  # Strike price
        T = 0.25 # 3 months
        r = 0.05 # Risk-free rate
        sigma = 0.2  # Volatility
        
        price = BlackScholesCalculator.option_price(S, K, T, r, sigma, OptionType.CALL)
        
        # ATM call should have positive value
        assert price > 0
        assert price < S  # Should be less than stock price
    
    def test_put_option_pricing(self):
        """Test put option pricing"""
        S = 100
        K = 100
        T = 0.25
        r = 0.05
        sigma = 0.2
        
        price = BlackScholesCalculator.option_price(S, K, T, r, sigma, OptionType.PUT)
        
        # ATM put should have positive value
        assert price > 0
        assert price < K  # Should be less than strike
    
    def test_delta_calculation(self):
        """Test delta calculation"""
        S = 100
        K = 110  # OTM call
        T = 0.25
        r = 0.05
        sigma = 0.2
        
        call_delta = BlackScholesCalculator.delta(S, K, T, r, sigma, OptionType.CALL)
        put_delta = BlackScholesCalculator.delta(S, K, T, r, sigma, OptionType.PUT)
        
        # Call delta should be between 0 and 1
        assert 0 < call_delta < 1
        
        # Put delta should be between -1 and 0
        assert -1 < put_delta < 0
        
        # Put-call parity for delta
        assert abs(call_delta - put_delta - 1.0) < 0.001


class TestDataModels:
    """Test data model functionality"""
    
    def test_stock_price_filtering(self):
        """Test stock price filtering"""
        stock = Stock(symbol="TEST", price=25.0, volume=100000)
        
        assert stock.is_low_priced(5.0, 50.0) == True
        assert stock.is_low_priced(30.0, 50.0) == False
    
    def test_option_liquidity(self):
        """Test option liquidity check"""
        option = OptionContract(
            symbol="TEST_230120P100",
            underlying_symbol="TEST",
            expiry=date(2023, 1, 20),
            strike=100.0,
            option_type=OptionType.PUT,
            price=2.50,
            bid=2.45,
            ask=2.55,
            volume=50,
            open_interest=200,
            implied_volatility=0.25,
            delta=-0.30,
            gamma=0.02,
            theta=-0.05,
            vega=0.15,
            rho=-0.10
        )
        
        assert option.is_liquid(min_volume=10, min_open_interest=100) == True
        assert option.is_liquid(min_volume=100, min_open_interest=100) == False


if __name__ == "__main__":
    pytest.main([__file__])