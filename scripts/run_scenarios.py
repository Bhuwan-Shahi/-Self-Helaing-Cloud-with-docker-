#!/usr/bin/env python3
"""
Automated Failure Injection Scenario Runner
Runs periodic failure scenarios to generate training data
"""

import time
import random
import logging
import argparse
from inject_failure import FailureInjector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ScenarioRunner:
    """Run automated failure scenarios"""
    
    def __init__(self):
        self.injector = FailureInjector()
        self.containers = [
            'test-web-server',
            'test-redis-db',
            'test-cpu-worker',
            'test-memory-worker',
            'test-io-worker',
            'test-unstable-service'
        ]
    
    def run_scenario_cycle(self, scenario_duration=120, rest_duration=180):
        """
        Run a cycle of failure scenarios
        Args:
            scenario_duration: How long each failure scenario runs (seconds)
            rest_duration: Rest period between scenarios (seconds)
        """
        scenarios = [
            {
                'name': 'CPU Overload',
                'action': lambda c: self.injector.cpu_stress(c, scenario_duration, cores=random.randint(2, 4))
            },
            {
                'name': 'Memory Pressure',
                'action': lambda c: self.injector.memory_stress(c, scenario_duration, memory_mb=random.randint(384, 768))
            },
            {
                'name': 'Disk I/O Stress',
                'action': lambda c: self.injector.disk_stress(c, scenario_duration, size_mb=random.randint(100, 300))
            },
            {
                'name': 'Network Stress',
                'action': lambda c: self.injector.network_stress(c, scenario_duration)
            },
            {
                'name': 'Container Pause',
                'action': lambda c: self.injector.pause_container(c, duration=min(scenario_duration, 45))
            }
        ]
        
        # Select random container and scenario
        container = random.choice(self.containers)
        scenario = random.choice(scenarios)
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Running scenario: {scenario['name']} on {container}")
        logger.info(f"Duration: {scenario_duration}s, Rest after: {rest_duration}s")
        logger.info(f"{'='*60}\n")
        
        try:
            scenario['action'](container)
            logger.info(f"Scenario initiated, waiting {scenario_duration}s for completion...")
            time.sleep(scenario_duration)
            
        except Exception as e:
            logger.error(f"Error running scenario: {e}")
        
        logger.info(f"Scenario complete. Resting for {rest_duration}s...\n")
        time.sleep(rest_duration)
    
    def run_continuous(self, cycles=None, scenario_duration=120, rest_duration=180):
        """
        Run continuous failure scenarios
        Args:
            cycles: Number of cycles to run (None for infinite)
            scenario_duration: Duration of each scenario
            rest_duration: Rest time between scenarios
        """
        logger.info("Starting automated failure injection scenarios")
        logger.info(f"Scenario duration: {scenario_duration}s, Rest duration: {rest_duration}s")
        logger.info(f"Cycles: {'Infinite' if cycles is None else cycles}")
        logger.info("Press Ctrl+C to stop\n")
        
        cycle_count = 0
        try:
            while cycles is None or cycle_count < cycles:
                cycle_count += 1
                logger.info(f"=== Cycle {cycle_count} ===")
                self.run_scenario_cycle(scenario_duration, rest_duration)
                
        except KeyboardInterrupt:
            logger.info("\nStopping scenario runner")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Automated Failure Injection Scenario Runner')
    parser.add_argument('--cycles', type=int, default=None,
                       help='Number of cycles to run (default: infinite)')
    parser.add_argument('--scenario-duration', type=int, default=120,
                       help='Duration of each scenario in seconds (default: 120)')
    parser.add_argument('--rest-duration', type=int, default=180,
                       help='Rest time between scenarios in seconds (default: 180)')
    
    args = parser.parse_args()
    
    runner = ScenarioRunner()
    runner.run_continuous(
        cycles=args.cycles,
        scenario_duration=args.scenario_duration,
        rest_duration=args.rest_duration
    )
