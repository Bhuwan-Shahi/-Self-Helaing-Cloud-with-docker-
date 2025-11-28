#!/usr/bin/env python3
"""
Unit tests for the LiveHealthPredictor class
"""

import unittest
from unittest.mock import Mock, patch
import docker
import numpy as np
from healing.live_predictor import LiveHealthPredictor

class TestLiveHealthPredictor(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures"""
        self.predictor = LiveHealthPredictor(
            model_path='ml/models/container_health_model_improved.pkl',
            prediction_log='data/predictions.jsonl',
            prediction_interval=5
        )
        
    def test_metric_collection(self):
        """Test container metric collection"""
        # Mock container stats
        mock_stats = {
            'cpu_stats': {
                'cpu_usage': {'total_usage': 100000},
                'system_cpu_usage': 1000000,
                'online_cpus': 4
            },
            'precpu_stats': {
                'cpu_usage': {'total_usage': 90000},
                'system_cpu_usage': 900000
            },
            'memory_stats': {
                'usage': 1024 * 1024 * 100,  # 100MB
                'limit': 1024 * 1024 * 1000  # 1GB
            },
            'networks': {
                'eth0': {
                    'rx_bytes': 1024 * 100,
                    'tx_bytes': 1024 * 200
                }
            }
        }
        
        # Mock container
        mock_container = Mock()
        mock_container.stats.return_value = mock_stats
        mock_container.name = 'test-container'
        mock_container.id = '123456789abc'
        
        metrics = self.predictor.get_container_metrics(mock_container)
        
        self.assertIsNotNone(metrics)
        self.assertGreaterEqual(metrics['cpu_percent'], 0)
        self.assertGreaterEqual(metrics['memory_percent'], 0)
        
    def test_feature_engineering(self):
        """Test feature engineering functionality"""
        test_metrics = {
            'timestamp': '2025-11-04T10:00:00',
            'container_id': '123456789abc',
            'container_name': 'test-container',
            'cpu_percent': 50.0,
            'memory_percent': 60.0,
            'restarts': 0,
            'status': 'running'
        }
        
        engineered = self.predictor.engineer_features(test_metrics, 'test-container')
        
        required_features = [
            'cpu_rolling_mean',
            'memory_rolling_mean',
            'cpu_delta',
            'memory_delta'
        ]
        
        for feature in required_features:
            self.assertIn(feature, engineered)
            
    def test_health_prediction(self):
        """Test health state prediction"""
        test_metrics = {
            'cpu_percent': 50.0,
            'memory_percent': 60.0,
            'restarts': 0,
            'uptime_seconds': 3600,
            'cpu_rolling_mean': 45.0,
            'memory_rolling_mean': 55.0,
            'cpu_delta': 5.0,
            'memory_delta': 5.0
        }
        
        prediction = self.predictor.predict_health(test_metrics)
        
        self.assertIn('predicted_health', prediction)
        self.assertIn('confidence', prediction)
        self.assertIn('probabilities', prediction)
        self.assertGreaterEqual(prediction['confidence'], 0.0)
        self.assertLessEqual(prediction['confidence'], 1.0)
        
    def test_log_prediction(self):
        """Test prediction logging"""
        test_metrics = {
            'timestamp': '2025-11-04T10:00:00',
            'container_id': '123456789abc',
            'container_name': 'test-container',
            'cpu_percent': 50.0,
            'memory_percent': 60.0,
            'restarts': 0,
            'status': 'running'
        }
        
        test_prediction = {
            'predicted_health': 'healthy',
            'confidence': 0.95,
            'probabilities': {'healthy': 0.95, 'degraded': 0.03, 'critical': 0.02}
        }
        
        # Test that logging doesn't raise exceptions
        try:
            self.predictor.log_prediction('test-container', test_metrics, test_prediction)
            logging_successful = True
        except Exception:
            logging_successful = False
            
        self.assertTrue(logging_successful)

if __name__ == '__main__':
    unittest.main()
