#!/usr/bin/env python3
"""
Docker Container Metrics Collector
Collects CPU, memory, network, disk I/O, and health metrics from running containers
"""

import docker
import time
import csv
import os
from datetime import datetime
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MetricsCollector:
    """Collects metrics from Docker containers"""
    
    def __init__(self, data_dir='./data', csv_filename='metrics_log.csv'):
        self.client = docker.from_env()
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.csv_path = self.data_dir / csv_filename
        self.initialize_csv()
        
    def initialize_csv(self):
        """Create CSV file with headers if it doesn't exist"""
        if not self.csv_path.exists():
            headers = [
                'timestamp',
                'container_id',
                'container_name',
                'image',
                'cpu_percent',
                'memory_usage_mb',
                'memory_limit_mb',
                'memory_percent',
                'network_rx_kb',
                'network_tx_kb',
                'block_read_mb',
                'block_write_mb',
                'pids',
                'status',
                'health_status',
                'restarts',
                'uptime_seconds'
            ]
            
            with open(self.csv_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
            logger.info(f"Created new CSV file: {self.csv_path}")
        else:
            logger.info(f"Using existing CSV file: {self.csv_path}")
    
    def get_container_metrics(self, container):
        """Extract metrics from a single container"""
        try:
            # Get container stats
            stats = container.stats(stream=False)
            
            # Calculate CPU percentage
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            cpu_count = stats['cpu_stats']['online_cpus']
            
            cpu_percent = 0.0
            if system_delta > 0 and cpu_delta > 0:
                cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0
            
            # Memory metrics
            memory_usage = stats['memory_stats'].get('usage', 0)
            memory_limit = stats['memory_stats'].get('limit', 1)
            memory_percent = (memory_usage / memory_limit) * 100 if memory_limit > 0 else 0
            
            # Network metrics
            networks = stats.get('networks', {})
            network_rx = sum(net['rx_bytes'] for net in networks.values()) / 1024  # KB
            network_tx = sum(net['tx_bytes'] for net in networks.values()) / 1024  # KB
            
            # Disk I/O metrics
            blk_read = 0
            blk_write = 0
            io_stats = stats.get('blkio_stats', {}).get('io_service_bytes_recursive', [])
            if io_stats:
                for entry in io_stats:
                    if entry['op'] == 'read':
                        blk_read += entry['value']
                    elif entry['op'] == 'write':
                        blk_write += entry['value']
            
            # Container info
            container.reload()
            status = container.status
            attrs = container.attrs
            
            # Health status
            health_status = 'unknown'
            if 'Health' in attrs.get('State', {}):
                health_status = attrs['State']['Health']['Status']
            elif status == 'running':
                health_status = 'healthy'
            elif status in ['exited', 'dead']:
                health_status = 'failed'
            
            # Restart count
            restarts = attrs['RestartCount']
            
            # Uptime calculation
            started_at = attrs['State']['StartedAt']
            if started_at and started_at != '0001-01-01T00:00:00Z':
                start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                uptime = (datetime.now(start_time.tzinfo) - start_time).total_seconds()
            else:
                uptime = 0
            
            # PIDs
            pids = stats.get('pids_stats', {}).get('current', 0)
            
            return {
                'timestamp': datetime.now().isoformat(),
                'container_id': container.short_id,
                'container_name': container.name,
                'image': container.image.tags[0] if container.image.tags else 'unknown',
                'cpu_percent': round(cpu_percent, 2),
                'memory_usage_mb': round(memory_usage / (1024 * 1024), 2),
                'memory_limit_mb': round(memory_limit / (1024 * 1024), 2),
                'memory_percent': round(memory_percent, 2),
                'network_rx_kb': round(network_rx, 2),
                'network_tx_kb': round(network_tx, 2),
                'block_read_mb': round(blk_read / (1024 * 1024), 2),
                'block_write_mb': round(blk_write / (1024 * 1024), 2),
                'pids': pids,
                'status': status,
                'health_status': health_status,
                'restarts': restarts,
                'uptime_seconds': int(uptime)
            }
            
        except Exception as e:
            logger.error(f"Error collecting metrics for {container.name}: {e}")
            return None
    
    def collect_all_metrics(self):
        """Collect metrics from all running containers"""
        try:
            containers = self.client.containers.list(all=True)
            metrics_list = []
            
            for container in containers:
                if container.status in ['running', 'restarting']:
                    metrics = self.get_container_metrics(container)
                    if metrics:
                        metrics_list.append(metrics)
                        logger.debug(f"Collected metrics for {container.name}")
            
            return metrics_list
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
            return []
    
    def save_metrics(self, metrics_list):
        """Save metrics to CSV file"""
        if not metrics_list:
            logger.warning("No metrics to save")
            return
        
        try:
            with open(self.csv_path, 'a', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=metrics_list[0].keys())
                writer.writerows(metrics_list)
            
            logger.info(f"Saved {len(metrics_list)} metric records")
            
        except Exception as e:
            logger.error(f"Error saving metrics: {e}")
    
    def run_continuous(self, interval=10):
        """Continuously collect metrics at specified interval"""
        logger.info(f"Starting continuous metrics collection (interval: {interval}s)")
        logger.info(f"Data will be saved to: {self.csv_path}")
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                start_time = time.time()
                
                metrics = self.collect_all_metrics()
                self.save_metrics(metrics)
                
                elapsed = time.time() - start_time
                sleep_time = max(0, interval - elapsed)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                    
        except KeyboardInterrupt:
            logger.info("\nStopping metrics collection")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Docker Container Metrics Collector')
    parser.add_argument('--interval', type=int, default=10,
                       help='Collection interval in seconds (default: 10)')
    parser.add_argument('--data-dir', type=str, default='./data',
                       help='Directory to store collected data (default: ./data)')
    parser.add_argument('--csv-file', type=str, default='metrics_log.csv',
                       help='CSV filename (default: metrics_log.csv)')
    
    args = parser.parse_args()
    
    collector = MetricsCollector(data_dir=args.data_dir, csv_filename=args.csv_file)
    collector.run_continuous(interval=args.interval)
