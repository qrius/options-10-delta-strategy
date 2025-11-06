"""
Sample script to run a quick backtest demonstration
"""
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from datetime import date
from src.backtest.engine import BacktestEngine, BacktestConfig
from src.data.data_utils import MarketDataManager
import logging

def run_demo():
    """Run a demonstration backtest"""
    
    # Setup basic logging
    logging.basicConfig(level=logging.INFO, 
                       format='%(asctime)s - %(levelname)s - %(message)s')
    
    logger = logging.getLogger(__name__)
    logger.info("Starting Options 10-Delta Strategy Demo")
    
    # Create a short backtest configuration
    config = BacktestConfig(
        start_date=date(2023, 1, 1),
        end_date=date(2023, 3, 31),  # 3-month demo
        initial_capital=50000,        # Smaller capital for demo
        max_positions=5,              # Fewer positions
        profit_target=0.5,           # 50% profit target
        stop_loss=-2.0               # 200% stop loss
    )
    
    logger.info(f"Demo period: {config.start_date} to {config.end_date}")
    logger.info(f"Initial capital: ${config.initial_capital:,.0f}")
    
    # Run backtest
    engine = BacktestEngine(config)
    results = engine.run_backtest()
    
    # Display results
    engine.print_results(results)
    
    # Save results
    data_manager = MarketDataManager()
    data_manager.save_backtest_results(results, "demo_backtest")
    
    logger.info("Demo completed! Check the 'data' directory for detailed results.")
    
    return results

if __name__ == "__main__":
    run_demo()