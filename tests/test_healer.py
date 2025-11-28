#!/usr/bin/env python3
"""
Basic unit tests for Self-Healing System
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import docker
from healing.auto_healer import AutoHealer

class TestAutoHealer(unittest.TestCase):
    """Test cases for AutoHealer class"""
    
    def setUp(self):
        """Set up test environment"""
        with patch('docker.from_env'):
            self.healer = AutoHealer()
    
    def test_restart_container(self):
        """Test container restart functionality"""
        # Mock the docker client in the healer instance
        mock_container = Mock()
        mock_container.restart = Mock(return_value=None)
        
        self.healer.docker_client.containers.get = Mock(return_value=mock_container)
        
        # Test successful restart
        result = self.healer.restart_container('test-container', 'test123', 'critical')
        self.assertTrue(result)
        mock_container.restart.assert_called_once_with(timeout=10)
        
        # Verify logging was called
        self.healer.docker_client.containers.get.assert_called_once_with('test123')
    
    def test_process_prediction_critical(self):
        """Test prediction processing for critical health state"""
        test_prediction = {
            'container_name': 'test-container',
            'container_id': 'test123',
            'prediction': {
                'predicted_health': 'critical',
                'confidence': 0.95
            }
        }
        
        # Mock the restart_container method
        with patch.object(self.healer, 'restart_container', return_value=True) as mock_restart:
            self.healer.process_prediction(test_prediction)
            
            # Verify restart was called with correct arguments
            mock_restart.assert_called_once_with(
                'test-container',
                'test123',
                'critical'
            )
    
    def test_cooldown_period(self):
        """Test cooldown period functionality"""
        test_prediction = {
            'container_name': 'test-container',
            'container_id': 'test123',
            'prediction': {
                'predicted_health': 'critical',
                'confidence': 0.95
            }
        }
        
        # Mock the docker client
        mock_container = Mock()
        mock_container.restart = Mock(return_value=None)
        self.healer.docker_client.containers.get = Mock(return_value=mock_container)
        
        # First call should succeed
        result1 = self.healer.restart_container('test-container', 'test123', 'critical')
        self.assertTrue(result1)
        
        # Immediate second call should be blocked by cooldown
        result2 = self.healer.restart_container('test-container', 'test123', 'critical')
        self.assertFalse(result2)
    
    def test_max_restart_attempts(self):
        """Test max restart attempts limit"""
        mock_container = Mock()
        mock_container.restart = Mock(return_value=None)
        self.healer.docker_client.containers.get = Mock(return_value=mock_container)
        
        # Set restart count to max
        self.healer.restart_count['test-container'] = 3
        
        # Next restart should fail
        result = self.healer.restart_container('test-container', 'test123', 'critical')
        self.assertFalse(result)
    
    def test_can_take_action(self):
        """Test action permission check"""
        container_name = 'test-container'
        
        # No prior action, should allow
        self.assertTrue(self.healer.can_take_action(container_name))
        
        # Set action time to now, should block
        from datetime import datetime
        self.healer.last_action_time[container_name] = datetime.now()
        self.assertFalse(self.healer.can_take_action(container_name))
        
        # Set action time to past, should allow
        from datetime import timedelta
        self.healer.last_action_time[container_name] = datetime.now() - timedelta(seconds=150)
        self.assertTrue(self.healer.can_take_action(container_name))

if __name__ == '__main__':
    unittest.main()
