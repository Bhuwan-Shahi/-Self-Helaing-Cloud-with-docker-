#!/usr/bin/env python3
"""
Integrated Self-Healing System
Combines real-time prediction with automatic healing
"""

import sys
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from healing.live_predictor import LiveHealthPredictor
from healing.auto_healer import AutoHealer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SelfHealingSystem:
    """Complete self-healing cloud infrastructure system"""
    
    def __init__(self, 
                 prediction_interval=5,
                 cooldown_seconds=120,
                 max_restart_attempts=3):
        """
        Initialize self-healing system
        
        Args:
            prediction_interval: Seconds between predictions
            cooldown_seconds: Min time between actions on same container
            max_restart_attempts: Max restarts before admin alert
        """
        logger.info("=" * 70)
        logger.info("SELF-HEALING CLOUD INFRASTRUCTURE SYSTEM")
        logger.info("=" * 70)
        
        # Initialize components
        self.predictor = LiveHealthPredictor(
            prediction_interval=prediction_interval
        )
        
        self.healer = AutoHealer(
            cooldown_seconds=cooldown_seconds,
            max_restart_attempts=max_restart_attempts
        )
        
        self.prediction_interval = prediction_interval
        
        logger.info(f"Prediction Interval: {prediction_interval}s")
        logger.info(f"Cooldown Period: {cooldown_seconds}s")
        logger.info(f"Max Restart Attempts: {max_restart_attempts}")
        logger.info("=" * 70)
    
    def run(self, container_filter=None, max_iterations=None):
        """
        Run the integrated system
        
        Args:
            container_filter: List of container names to monitor
            max_iterations: Stop after N iterations (None = infinite)
        """
        logger.info("\n🚀 Starting Self-Healing System...")
        logger.info("Press Ctrl+C to stop\n")
        
        iteration = 0
        
        try:
            while True:
                iteration += 1
                
                if max_iterations and iteration > max_iterations:
                    logger.info(f"Reached max iterations ({max_iterations})")
                    break
                
                logger.info(f"\n{'='*70}")
                logger.info(f"Cycle {iteration}")
                logger.info(f"{'='*70}")
                
                # Step 1: Monitor and predict
                predictions = self.predictor.monitor_containers(container_filter)
                
                # Step 2: Auto-heal based on predictions
                if predictions:
                    logger.info(f"\n🔧 Processing {len(predictions)} predictions...")
                    
                    for prediction in predictions:
                        self.healer.process_prediction(prediction)
                else:
                    logger.warning("No containers found to monitor")
                
                # Wait for next cycle
                import time
                time.sleep(self.prediction_interval)
                
        except KeyboardInterrupt:
            logger.info("\n\n🛑 Stopping Self-Healing System...")
            self.healer.print_summary()
            logger.info(f"Total cycles completed: {iteration}")
        
        except Exception as e:
            logger.error(f"System error: {e}", exc_info=True)
            raise


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Self-Healing Cloud Infrastructure System - LIVE PRODUCTION MODE',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default settings
  python healing/integrated_system.py
  
  # Monitor specific containers
  python healing/integrated_system.py --containers test-web-server test-redis-db
  
  # Run for 10 cycles then stop
  python healing/integrated_system.py --iterations 10
  
  # Custom intervals and limits
  python healing/integrated_system.py --interval 10 --cooldown 60 --max-restarts 5
        """
    )
    
    parser.add_argument('--interval', type=int, default=5,
                       help='Prediction interval in seconds (default: 5)')
    parser.add_argument('--cooldown', type=int, default=120,
                       help='Cooldown between actions (default: 120s)')
    parser.add_argument('--max-restarts', type=int, default=3,
                       help='Max restart attempts (default: 3)')
    parser.add_argument('--containers', nargs='+',
                       help='Specific containers to monitor (default: all)')
    parser.add_argument('--iterations', type=int,
                       help='Max iterations (default: infinite)')
    
    args = parser.parse_args()
    
    logger.warning("\n🚀 RUNNING IN LIVE PRODUCTION MODE 🚀\n")
    
    # Initialize system
    system = SelfHealingSystem(
        prediction_interval=args.interval,
        cooldown_seconds=args.cooldown,
        max_restart_attempts=args.max_restarts
    )
    
    # Run
    system.run(
        container_filter=args.containers,
        max_iterations=args.iterations
    )


if __name__ == "__main__":
    main()
