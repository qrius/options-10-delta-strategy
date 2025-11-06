"""
Main backtest runner for 10-Delta Put Spread Strategy
"""
import logging
from datetime import date, timedelta
import argparse

from src.backtest.engine import BacktestEngine, BacktestConfig
from src.data.data_utils import MarketDataManager


def setup_logging(log_level: str = "INFO"):
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('backtest.log'),
            logging.StreamHandler()
        ]
    )


def main():
    """Main entry point for backtesting"""
    
    parser = argparse.ArgumentParser(description='Options 10-Delta Strategy Backtest')
    parser.add_argument('--start-date', type=str, default='2023-01-01', 
                       help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, default='2023-12-31',
                       help='End date (YYYY-MM-DD)')
    parser.add_argument('--capital', type=float, default=100000,
                       help='Initial capital')
    parser.add_argument('--max-positions', type=int, default=10,
                       help='Maximum simultaneous positions')
    parser.add_argument('--position-size', type=float, default=0.05,
                       help='Position size as percentage of portfolio')
    parser.add_argument('--profit-target', type=float, default=0.5,
                       help='Profit target as multiple of credit')
    parser.add_argument('--stop-loss', type=float, default=-2.0,
                       help='Stop loss as multiple of credit')
    parser.add_argument('--log-level', type=str, default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'])
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Starting 10-Delta Put Spread Strategy Backtest")
    
    try:
        # Parse dates
        start_date = date.fromisoformat(args.start_date)
        end_date = date.fromisoformat(args.end_date)
        
        # Create backtest configuration
        config = BacktestConfig(
            start_date=start_date,
            end_date=end_date,
            initial_capital=args.capital,
            max_positions=args.max_positions,
            position_size_pct=args.position_size,
            profit_target=args.profit_target,
            stop_loss=args.stop_loss
        )
        
        # Initialize backtest engine
        engine = BacktestEngine(config)
        
        # Run backtest
        logger.info("Running backtest...")
        results = engine.run_backtest()
        
        # Print results
        engine.print_results(results)
        
        # Save results
        data_manager = MarketDataManager()
        filename = f"backtest_{start_date}_{end_date}"
        data_manager.save_backtest_results(results, filename)
        
        logger.info("Backtest completed successfully")
        
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        raise


if __name__ == "__main__":
    main()