#!/usr/bin/env python3
"""
Unit Tests for Self-Healing System
"""

import unittest
from unittest.mock import Mock, patch
import docker
from healing.integrated_system import SelfHealingSystem

class TestSelfHealingSystem(unittest.TestCase):
    
    def setUp(self):
        """Set up test environment before each test"""
        self.system = SelfHealingSystem()
    
    def test_container_health_prediction(self):
        """Test that system correctly predicts container health"""
        # Mock container stats
        mock_stats = {
            'cpu_stats': {
                'cpu_usage': {'total_usage': 100000},
                'system_cpu_usage': 1000000,
                'online_cpus': 4
            },
            'memory_stats': {
                'usage': 1024 * 1024 * 800,  # 800MB
                'limit': 1024 * 1024 * 1000  # 1GB
            },
            'networks': {'eth0': {'rx_bytes': 1000, 'tx_bytes': 2000}}
        }
        
        # Mock container
        with patch('docker.from_env') as mock_docker:
            mock_container = Mock()
            mock_container.name = 'test-container'
            mock_container.id = 'test123'
            mock_container.stats.return_value = mock_stats
            mock_docker.return_value.containers.list.return_value = [mock_container]
            
            # Get prediction
            predictions = self.system.predictor.monitor_containers([mock_container.name])
            
            # Verify prediction format
            self.assertTrue(len(predictions) > 0)
            prediction = predictions[0]
            self.assertIn('prediction', prediction)
            self.assertIn('predicted_health', prediction['prediction'])
            self.assertIn('confidence', prediction['prediction'])
    
    def test_healing_action_execution(self):
        """Test healing action execution"""
        with patch('docker.from_env') as mock_docker:
            mock_container = Mock()
            mock_container.name = 'test-container'
            mock_container.id = 'test123'
            
            # Mock successful restart
            mock_container.restart = Mock()
            result = self.system.execute_healing_action(mock_container.id, 'critical')
            
            self.assertTrue(result)
            mock_container.restart.assert_called_once()
    
    def test_metric_collection(self):
        """Test system collects correct metrics"""
        # Mock container with high CPU usage
        mock_stats = {
            'cpu_stats': {
                'cpu_usage': {'total_usage': 900000},
                'system_cpu_usage': 1000000,
                'online_cpus': 4
            },
            'memory_stats': {
                'usage': 1024 * 1024 * 900,  # 900MB
                'limit': 1024 * 1024 * 1000  # 1GB
            }
        }
        
        with patch('docker.from_env') as mock_docker:
            mock_container = Mock()
            mock_container.stats.return_value = mock_stats
            metrics = self.system.collect_container_metrics(mock_container)
            
            self.assertIn('cpu_percent', metrics)
            self.assertIn('memory_percent', metrics)
            self.assertGreater(metrics['cpu_percent'], 80)  # Should detect high CPU
            self.assertGreater(metrics['memory_percent'], 80)  # Should detect high memory
    
    def test_safety_mechanisms(self):
        """Test safety mechanisms prevent excessive healing"""
        container_id = 'test123'
        
        # First healing attempt should succeed
        result1 = self.system.execute_healing_action(container_id, 'critical')
        self.assertTrue(result1)
        
        # Immediate second attempt should be blocked by cooldown
        result2 = self.system.execute_healing_action(container_id, 'critical')
        self.assertFalse(result2)  # Should be blocked by cooldown
        
        # Mock multiple healing attempts
        for _ in range(5):
            self.system.execute_healing_action(container_id, 'critical')
        
        # Should be blocked after max attempts
        result3 = self.system.execute_healing_action(container_id, 'critical')
        self.assertFalse(result3)
    
    def test_prediction_logging(self):
        """Test prediction logging functionality"""
        test_prediction = {
            'container_id': 'test123',
            'predicted_health': 'healthy',
            'confidence': 0.95,
            'timestamp': '2025-11-04T10:00:00'
        }
        
        # Test log writing
        try:
            self.system.log_prediction(test_prediction)
            logging_successful = True
        except Exception:
            logging_successful = False
        
        self.assertTrue(logging_successful)
    
    def test_integrated_workflow(self):
        """Test complete monitoring and healing workflow"""
        with patch('docker.from_env') as mock_docker:
            # Mock unhealthy container
            mock_container = Mock()
            mock_container.name = 'test-container'
            mock_container.id = 'test123'
            mock_container.stats.return_value = {
                'cpu_stats': {
                    'cpu_usage': {'total_usage': 950000},
                    'system_cpu_usage': 1000000,
                    'online_cpus': 4
                },
                'memory_stats': {
                    'usage': 1024 * 1024 * 950,  # 950MB
                    'limit': 1024 * 1024 * 1000  # 1GB
                }
            }
            
            mock_docker.return_value.containers.list.return_value = [mock_container]
            
            # Run monitoring cycle
            self.system.monitor_and_heal()
            
            # Verify container was restarted
            mock_container.restart.assert_called_once()

if __name__ == '__main__':
    unittest.main()
