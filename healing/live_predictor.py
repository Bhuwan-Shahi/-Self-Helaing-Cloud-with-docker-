#!/usr/bin/env python3
"""
Real-Time Container Health Predictor
Continuously monitors containers and predicts health status using trained ML model
"""

import docker
import joblib
import pandas as pd
import numpy as np
import time
import logging
from datetime import datetime
from pathlib import Path
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LiveHealthPredictor:
    """Real-time container health prediction service"""
    
    def __init__(self, model_path='ml/models/container_health_model_improved.pkl', 
                 prediction_log='data/predictions.jsonl',
                 prediction_interval=5):
        """
        Initialize live predictor
        
        Args:
            model_path: Path to trained model
            prediction_log: Path to store predictions
            prediction_interval: Seconds between predictions
        """
        self.docker_client = docker.from_env()
        self.model_path = model_path
        self.prediction_log = Path(prediction_log)
        self.prediction_interval = prediction_interval
        
        self.model = None
        self.label_encoder = None
        self.feature_cols = None
        
        # Store historical metrics for feature engineering (rolling stats)
        self.metrics_history = {}  # {container_name: [recent_metrics]}
        self.max_history = 10  # Keep last 10 records per container
        
        # Load model
        self._load_model()
        
        logger.info(f"LiveHealthPredictor initialized")
        logger.info(f"Prediction interval: {prediction_interval}s")
        logger.info(f"Predictions will be logged to: {prediction_log}")
    
    def _load_model(self):
        """Load trained ML model"""
        logger.info(f"Loading model from {self.model_path}")
        
        model_data = joblib.load(self.model_path)
        self.model = model_data['model']
        self.label_encoder = model_data['label_encoder']
        self.feature_cols = model_data['feature_cols']
        
        logger.info(f"Model loaded successfully")
        logger.info(f"Feature columns: {len(self.feature_cols)}")
        logger.info(f"Health classes: {list(self.label_encoder.classes_)}")
    
    def get_container_metrics(self, container):
        """Extract metrics from a single container"""
        try:
            stats = container.stats(stream=False)
            
            # CPU calculation
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            cpu_count = stats['cpu_stats']['online_cpus']
            cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0 if system_delta > 0 else 0.0
            
            # Memory
            memory_usage = stats['memory_stats'].get('usage', 0) / (1024 * 1024)  # MB
            memory_limit = stats['memory_stats'].get('limit', 1) / (1024 * 1024)  # MB
            memory_percent = (memory_usage / memory_limit) * 100 if memory_limit > 0 else 0
            
            # Network
            networks = stats.get('networks', {})
            network_rx = sum(net['rx_bytes'] for net in networks.values()) / 1024  # KB
            network_tx = sum(net['tx_bytes'] for net in networks.values()) / 1024  # KB
            
            # Block I/O
            blkio_stats = stats.get('blkio_stats', {}).get('io_service_bytes_recursive', [])
            block_read = sum(stat['value'] for stat in blkio_stats 
                           if stat.get('op') == 'read') / (1024 * 1024)  # MB
            block_write = sum(stat['value'] for stat in blkio_stats 
                            if stat.get('op') == 'write') / (1024 * 1024)  # MB
            
            # Container info
            container.reload()
            attrs = container.attrs
            state = attrs['State']
            
            metrics = {
                'timestamp': datetime.now(),
                'container_id': container.id[:12],
                'container_name': container.name,
                'image': container.image.tags[0] if container.image.tags else 'unknown',
                'cpu_percent': round(cpu_percent, 2),
                'memory_usage_mb': round(memory_usage, 2),
                'memory_limit_mb': round(memory_limit, 2),
                'memory_percent': round(memory_percent, 2),
                'network_rx_kb': round(network_rx, 2),
                'network_tx_kb': round(network_tx, 2),
                'block_read_mb': round(block_read, 2),
                'block_write_mb': round(block_write, 2),
                'pids': stats.get('pids_stats', {}).get('current', 0),
                'status': state.get('Status', 'unknown'),
                'health_status': state.get('Health', {}).get('Status', 'none'),
                'restarts': attrs['RestartCount'],
                'uptime_seconds': self._calculate_uptime(state)
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error getting metrics for {container.name}: {e}")
            return None
    
    def _calculate_uptime(self, state):
        """Calculate container uptime in seconds"""
        if state.get('StartedAt'):
            started = datetime.fromisoformat(state['StartedAt'].replace('Z', '+00:00'))
            uptime = (datetime.now(started.tzinfo) - started).total_seconds()
            return max(0, uptime)
        return 0
    
    def engineer_features(self, metrics, container_name):
        """Engineer features from raw metrics (including rolling stats)"""
        # Add to history
        if container_name not in self.metrics_history:
            self.metrics_history[container_name] = []
        
        self.metrics_history[container_name].append(metrics)
        
        # Keep only recent history
        if len(self.metrics_history[container_name]) > self.max_history:
            self.metrics_history[container_name].pop(0)
        
        history = self.metrics_history[container_name]
        
        # Calculate rolling statistics
        if len(history) >= 2:
            recent_cpu = [m['cpu_percent'] for m in history[-5:]]
            recent_mem = [m['memory_percent'] for m in history[-5:]]
            
            metrics['cpu_rolling_mean'] = np.mean(recent_cpu)
            metrics['memory_rolling_mean'] = np.mean(recent_mem)
            metrics['cpu_rolling_std'] = np.std(recent_cpu) if len(recent_cpu) > 1 else 0
            metrics['memory_rolling_std'] = np.std(recent_mem) if len(recent_mem) > 1 else 0
            
            # Deltas
            metrics['cpu_delta'] = history[-1]['cpu_percent'] - history[-2]['cpu_percent']
            metrics['memory_delta'] = history[-1]['memory_percent'] - history[-2]['memory_percent']
            metrics['restart_rate'] = history[-1]['restarts'] - history[-2]['restarts']
        else:
            # First observation - no rolling stats
            metrics['cpu_rolling_mean'] = metrics['cpu_percent']
            metrics['memory_rolling_mean'] = metrics['memory_percent']
            metrics['cpu_rolling_std'] = 0
            metrics['memory_rolling_std'] = 0
            metrics['cpu_delta'] = 0
            metrics['memory_delta'] = 0
            metrics['restart_rate'] = 0
        
        # Derived features
        metrics['memory_utilization_ratio'] = metrics['memory_usage_mb'] / (metrics['memory_limit_mb'] + 1)
        metrics['disk_io_total'] = metrics['block_read_mb'] + metrics['block_write_mb']
        metrics['network_io_total'] = metrics['network_rx_kb'] + metrics['network_tx_kb']
        
        return metrics
    
    def predict_health(self, metrics):
        """Predict health status from metrics"""
        # Create feature vector
        feature_vector = pd.DataFrame([{col: metrics.get(col, 0) for col in self.feature_cols}])
        
        # Predict
        prediction = self.model.predict(feature_vector)[0]
        probabilities = self.model.predict_proba(feature_vector)[0]
        
        # Decode label
        health_status = self.label_encoder.inverse_transform([prediction])[0]
        confidence = probabilities[prediction]
        
        # Get all class probabilities
        prob_dict = {
            self.label_encoder.classes_[i]: float(prob) 
            for i, prob in enumerate(probabilities)
        }
        
        return {
            'predicted_health': health_status,
            'confidence': float(confidence),
            'probabilities': prob_dict
        }
    
    def log_prediction(self, container_name, metrics, prediction):
        """Log prediction to file"""
        log_entry = {
            'timestamp': metrics['timestamp'].isoformat(),
            'container_name': container_name,
            'container_id': metrics['container_id'],
            'cpu_percent': metrics['cpu_percent'],
            'memory_percent': metrics['memory_percent'],
            'restarts': metrics['restarts'],
            'uptime_seconds': metrics['uptime_seconds'],
            'actual_status': metrics['status'],
            'predicted_health': prediction['predicted_health'],
            'confidence': prediction['confidence'],
            'probabilities': prediction['probabilities']
        }
        
        # Append to JSONL file
        with open(self.prediction_log, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
    
    def monitor_containers(self, container_filter=None):
        """
        Monitor all containers and predict health
        
        Args:
            container_filter: List of container names to monitor (None = all)
        """
        try:
            containers = self.docker_client.containers.list(all=False)
            
            if container_filter:
                containers = [c for c in containers if c.name in container_filter]
            
            predictions = []
            
            for container in containers:
                # Get metrics
                metrics = self.get_container_metrics(container)
                if not metrics:
                    continue
                
                # Engineer features
                metrics = self.engineer_features(metrics, container.name)
                
                # Predict health
                prediction = self.predict_health(metrics)
                
                # Log
                self.log_prediction(container.name, metrics, prediction)
                
                # Store for return
                result = {
                    'container_name': container.name,
                    'container_id': metrics['container_id'],
                    'metrics': {
                        'cpu': metrics['cpu_percent'],
                        'memory': metrics['memory_percent'],
                        'restarts': metrics['restarts'],
                        'uptime': metrics['uptime_seconds']
                    },
                    'prediction': prediction
                }
                predictions.append(result)
                
                # Log to console
                status_emoji = {
                    'healthy': '✅',
                    'degraded': '⚠️',
                    'critical': '🔴',
                    'recovering': '🔄',
                    'failed': '❌'
                }
                emoji = status_emoji.get(prediction['predicted_health'], '❓')
                
                logger.info(
                    f"{emoji} {container.name}: {prediction['predicted_health'].upper()} "
                    f"(confidence: {prediction['confidence']:.2%}) | "
                    f"CPU: {metrics['cpu_percent']:.1f}%, "
                    f"MEM: {metrics['memory_percent']:.1f}%, "
                    f"Restarts: {metrics['restarts']}"
                )
            
            return predictions
            
        except Exception as e:
            logger.error(f"Error monitoring containers: {e}")
            return []
    
    def run_continuous(self, container_filter=None, max_iterations=None):
        """
        Run continuous monitoring loop
        
        Args:
            container_filter: List of container names to monitor
            max_iterations: Stop after N iterations (None = infinite)
        """
        logger.info("=" * 70)
        logger.info("STARTING CONTINUOUS HEALTH MONITORING")
        logger.info("=" * 70)
        logger.info(f"Monitoring interval: {self.prediction_interval}s")
        if container_filter:
            logger.info(f"Filtering containers: {container_filter}")
        logger.info("Press Ctrl+C to stop")
        logger.info("=" * 70)
        
        iteration = 0
        
        try:
            while True:
                iteration += 1
                
                if max_iterations and iteration > max_iterations:
                    logger.info(f"Reached max iterations ({max_iterations}). Stopping.")
                    break
                
                logger.info(f"\n--- Iteration {iteration} ---")
                
                # Monitor and predict
                predictions = self.monitor_containers(container_filter)
                
                # Check for critical containers
                critical_containers = [
                    p for p in predictions 
                    if p['prediction']['predicted_health'] in ['critical', 'degraded']
                ]
                
                if critical_containers:
                    logger.warning(f"\n⚠️  {len(critical_containers)} container(s) need attention!")
                    for c in critical_containers:
                        logger.warning(
                            f"   - {c['container_name']}: "
                            f"{c['prediction']['predicted_health'].upper()}"
                        )
                
                # Wait for next iteration
                time.sleep(self.prediction_interval)
                
        except KeyboardInterrupt:
            logger.info("\n\nStopping continuous monitoring...")
            logger.info(f"Total iterations: {iteration}")
        except Exception as e:
            logger.error(f"Error in continuous monitoring: {e}")
            raise


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Real-time container health monitoring')
    parser.add_argument('--interval', type=int, default=5, 
                       help='Prediction interval in seconds (default: 5)')
    parser.add_argument('--containers', nargs='+', 
                       help='Specific containers to monitor (default: all)')
    parser.add_argument('--iterations', type=int, 
                       help='Max iterations (default: infinite)')
    
    args = parser.parse_args()
    
    # Initialize predictor
    predictor = LiveHealthPredictor(prediction_interval=args.interval)
    
    # Run continuous monitoring
    predictor.run_continuous(
        container_filter=args.containers,
        max_iterations=args.iterations
    )


if __name__ == "__main__":
    main()
