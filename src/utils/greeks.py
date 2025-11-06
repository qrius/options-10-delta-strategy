"""
Greeks calculation engine using Black-Scholes model.
"""
import math
from typing import Tuple
from datetime import date

from data.models import OptionType, OptionContract

# Simple normal distribution approximation (Beasley-Springer-Moro algorithm)
def norm_cdf(x):
    """Cumulative normal distribution approximation"""
    if x < -7:
        return 0.0
    if x > 7:
        return 1.0
    
    # Use math.erf for better precision
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def norm_pdf(x):
    """Probability density function for standard normal"""
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


class BlackScholesCalculator:
    """Black-Scholes option pricing and Greeks calculator"""
    
    @staticmethod
    def _d1(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Calculate d1 parameter"""
        return (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    
    @staticmethod
    def _d2(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Calculate d2 parameter"""
        return BlackScholesCalculator._d1(S, K, T, r, sigma) - sigma * math.sqrt(T)
    
    @staticmethod
    def option_price(S: float, K: float, T: float, r: float, sigma: float, 
                    option_type: OptionType) -> float:
        """
        Calculate Black-Scholes option price
        
        Args:
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free rate
            sigma: Implied volatility
            option_type: CALL or PUT
        """
        if T <= 0:
            # Handle expiration case
            if option_type == OptionType.CALL:
                return max(S - K, 0)
            else:
                return max(K - S, 0)
        
        d1 = BlackScholesCalculator._d1(S, K, T, r, sigma)
        d2 = BlackScholesCalculator._d2(S, K, T, r, sigma)
        
        if option_type == OptionType.CALL:
            price = S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)
        else:  # PUT
            price = K * math.exp(-r * T) * norm_cdf(-d2) - S * norm_cdf(-d1)
        
        return max(price, 0)  # Ensure non-negative price
    
    @staticmethod
    def delta(S: float, K: float, T: float, r: float, sigma: float, 
              option_type: OptionType) -> float:
        """Calculate option delta"""
        if T <= 0:
            if option_type == OptionType.CALL:
                return 1.0 if S > K else 0.0
            else:
                return -1.0 if S < K else 0.0
        
        d1 = BlackScholesCalculator._d1(S, K, T, r, sigma)
        
        if option_type == OptionType.CALL:
            return norm_cdf(d1)
        else:  # PUT
            return -norm_cdf(-d1)
    
    @staticmethod
    def gamma(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Calculate option gamma (same for calls and puts)"""
        if T <= 0:
            return 0.0
        
        d1 = BlackScholesCalculator._d1(S, K, T, r, sigma)
        return norm_pdf(d1) / (S * sigma * math.sqrt(T))
    
    @staticmethod
    def theta(S: float, K: float, T: float, r: float, sigma: float, 
              option_type: OptionType) -> float:
        """Calculate option theta (time decay per day)"""
        if T <= 0:
            return 0.0
        
        d1 = BlackScholesCalculator._d1(S, K, T, r, sigma)
        d2 = BlackScholesCalculator._d2(S, K, T, r, sigma)
        
        common_term = -(S * norm_pdf(d1) * sigma) / (2 * math.sqrt(T))
        
        if option_type == OptionType.CALL:
            theta = common_term - r * K * math.exp(-r * T) * norm_cdf(d2)
        else:  # PUT
            theta = common_term + r * K * math.exp(-r * T) * norm_cdf(-d2)
        
        return theta / 365  # Convert to per-day theta
    
    @staticmethod
    def vega(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Calculate option vega (same for calls and puts)"""
        if T <= 0:
            return 0.0
        
        d1 = BlackScholesCalculator._d1(S, K, T, r, sigma)
        return S * norm_pdf(d1) * math.sqrt(T) / 100  # Per 1% change in IV
    
    @staticmethod
    def rho(S: float, K: float, T: float, r: float, sigma: float, 
            option_type: OptionType) -> float:
        """Calculate option rho"""
        if T <= 0:
            return 0.0
        
        d2 = BlackScholesCalculator._d2(S, K, T, r, sigma)
        
        if option_type == OptionType.CALL:
            return K * T * math.exp(-r * T) * norm_cdf(d2) / 100
        else:  # PUT
            return -K * T * math.exp(-r * T) * norm_cdf(-d2) / 100
    
    @staticmethod
    def all_greeks(S: float, K: float, T: float, r: float, sigma: float, 
                   option_type: OptionType) -> Tuple[float, float, float, float, float, float]:
        """
        Calculate option price and all Greeks at once for efficiency
        
        Returns: (price, delta, gamma, theta, vega, rho)
        """
        price = BlackScholesCalculator.option_price(S, K, T, r, sigma, option_type)
        delta_val = BlackScholesCalculator.delta(S, K, T, r, sigma, option_type)
        gamma_val = BlackScholesCalculator.gamma(S, K, T, r, sigma)
        theta_val = BlackScholesCalculator.theta(S, K, T, r, sigma, option_type)
        vega_val = BlackScholesCalculator.vega(S, K, T, r, sigma)
        rho_val = BlackScholesCalculator.rho(S, K, T, r, sigma, option_type)
        
        return price, delta_val, gamma_val, theta_val, vega_val, rho_val


class ImpliedVolatilityCalculator:
    """Calculate implied volatility using Newton-Raphson method"""
    
    @staticmethod
    def calculate_iv(market_price: float, S: float, K: float, T: float, r: float, 
                     option_type: OptionType, initial_guess: float = 0.2,
                     tolerance: float = 1e-6, max_iterations: int = 100) -> float:
        """
        Calculate implied volatility using Newton-Raphson method
        
        Args:
            market_price: Observed market price of the option
            S: Current stock price
            K: Strike price
            T: Time to expiration (in years)
            r: Risk-free rate
            option_type: CALL or PUT
            initial_guess: Starting point for IV calculation
            tolerance: Convergence tolerance
            max_iterations: Maximum number of iterations
        """
        if T <= 0:
            return 0.0
        
        sigma = initial_guess
        
        for _ in range(max_iterations):
            # Calculate price and vega at current sigma
            bs_price = BlackScholesCalculator.option_price(S, K, T, r, sigma, option_type)
            vega = BlackScholesCalculator.vega(S, K, T, r, sigma) * 100  # Convert back to per 100% change
            
            # Price difference
            price_diff = bs_price - market_price
            
            # Check convergence
            if abs(price_diff) < tolerance:
                return sigma
            
            # Avoid division by zero
            if abs(vega) < 1e-10:
                break
            
            # Newton-Raphson update
            sigma = sigma - price_diff / vega
            
            # Keep sigma positive and reasonable
            sigma = max(0.001, min(sigma, 5.0))
        
        return sigma


class GreeksEngine:
    """Main engine for calculating option Greeks and implied volatility"""
    
    def __init__(self, risk_free_rate: float = 0.05):
        self.risk_free_rate = risk_free_rate
        self.bs_calc = BlackScholesCalculator()
        self.iv_calc = ImpliedVolatilityCalculator()
    
    def update_option_greeks(self, option: OptionContract, 
                           underlying_price: float) -> OptionContract:
        """Update an option contract with calculated Greeks"""
        # Convert days to years
        T = option.days_to_expiry / 365.0
        
        # Calculate all Greeks
        price, delta, gamma, theta, vega, rho = self.bs_calc.all_greeks(
            S=underlying_price,
            K=option.strike,
            T=T,
            r=self.risk_free_rate,
            sigma=option.implied_volatility,
            option_type=option.option_type
        )
        
        # Update the option contract
        option.delta = delta
        option.gamma = gamma
        option.theta = theta
        option.vega = vega
        option.rho = rho
        
        return option
    
    def find_target_delta_strike(self, underlying_price: float, target_delta: float,
                                expiry_days: int, implied_vol: float,
                                option_type: OptionType, 
                                strike_increment: float = 0.5) -> float:
        """
        Find the strike price that produces the target delta
        
        Args:
            underlying_price: Current price of underlying
            target_delta: Target delta value (e.g., -0.10 for 10-delta put)
            expiry_days: Days to expiration
            implied_vol: Implied volatility to use
            option_type: CALL or PUT
            strike_increment: Strike price increments to search
        """
        T = expiry_days / 365.0
        
        # Initial strike guess based on delta
        if option_type == OptionType.PUT:
            # For puts, 10-delta is typically out-of-the-money
            start_strike = underlying_price * 0.7  # Start well OTM
            end_strike = underlying_price * 0.95
            target_delta = -abs(target_delta)  # Ensure negative for puts
        else:
            # For calls, 10-delta is typically out-of-the-money  
            start_strike = underlying_price * 1.05
            end_strike = underlying_price * 1.3
            target_delta = abs(target_delta)  # Ensure positive for calls
        
        best_strike = start_strike
        best_diff = float('inf')
        
        # Search through strike range
        current_strike = start_strike
        while current_strike <= end_strike:
            delta = self.bs_calc.delta(
                S=underlying_price,
                K=current_strike,
                T=T,
                r=self.risk_free_rate,
                sigma=implied_vol,
                option_type=option_type
            )
            
            diff = abs(delta - target_delta)
            if diff < best_diff:
                best_diff = diff
                best_strike = current_strike
            
            current_strike += strike_increment
        
        return best_strike