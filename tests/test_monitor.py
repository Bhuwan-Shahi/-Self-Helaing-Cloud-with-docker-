#!/usr/bin/env python3
"""
Unit tests for the ContainerMonitor class
"""

import unittest
from unittest.mock import Mock, patch
import docker
from healing.container_monitor import ContainerMonitor

class TestContainerMonitor(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures"""
        self.monitor = ContainerMonitor()
        
    def test_container_discovery(self):
        """Test container discovery functionality"""
        with patch('docker.from_env') as mock_docker:
            mock_client = Mock()
            mock_docker.return_value = mock_client
            
            # Mock containers
            mock_containers = [
                Mock(name='test-container-1', id='123'),
                Mock(name='test-container-2', id='456')
            ]
            mock_client.containers.list.return_value = mock_containers
            
            containers = self.monitor.get_running_containers()
            self.assertEqual(len(containers), 2)
            self.assertEqual(containers[0].name, 'test-container-1')
            
    def test_metric_collection(self):
        """Test metric collection from containers"""
        mock_container = Mock()
        mock_container.name = 'test-container'
        mock_container.id = '123456789abc'
        
        # Mock container stats
        mock_stats = {
            'cpu_stats': {'cpu_usage': {'total_usage': 100000}},
            'memory_stats': {'usage': 1024 * 1024 * 100},
            'networks': {'eth0': {'rx_bytes': 1000, 'tx_bytes': 2000}}
        }
        mock_container.stats.return_value = mock_stats
        
        metrics = self.monitor.collect_container_metrics(mock_container)
        self.assertIsNotNone(metrics)
        self.assertIn('cpu_usage', metrics)
        self.assertIn('memory_usage', metrics)
        
    def test_threshold_checks(self):
        """Test resource threshold checking"""
        test_metrics = {
            'cpu_usage': 90.5,
            'memory_usage': 85.2,
            'restart_count': 2
        }
        
        # Test CPU threshold
        self.assertTrue(
            self.monitor.check_cpu_threshold(test_metrics['cpu_usage'])
        )
        
        # Test memory threshold
        self.assertTrue(
            self.monitor.check_memory_threshold(test_metrics['memory_usage'])
        )
        
    def test_data_logging(self):
        """Test metric logging functionality"""
        test_data = {
            'container_name': 'test-container',
            'cpu_usage': 50.0,
            'memory_usage': 60.0,
            'timestamp': '2025-11-04T10:00:00'
        }
        
        # Test that logging doesn't raise exceptions
        try:
            self.monitor.log_metrics(test_data)
            logging_successful = True
        except Exception:
            logging_successful = False
            
        self.assertTrue(logging_successful)
        
    def test_metric_aggregation(self):
        """Test metric aggregation functionality"""
        test_metrics = [
            {'cpu_usage': 50.0, 'memory_usage': 60.0},
            {'cpu_usage': 60.0, 'memory_usage': 70.0},
            {'cpu_usage': 70.0, 'memory_usage': 80.0}
        ]
        
        aggregated = self.monitor.aggregate_metrics(test_metrics)
        self.assertEqual(aggregated['avg_cpu'], 60.0)
        self.assertEqual(aggregated['avg_memory'], 70.0)

if __name__ == '__main__':
    unittest.main()
