#!/usr/bin/env python3
"""
Basic tests for self-healing system components
"""

import unittest
from unittest.mock import Mock, patch
import docker
from healing.auto_healer import AutoHealer
from healing.live_predictor import LiveHealthPredictor

class TestBasicFunctionality(unittest.TestCase):
    """Basic functionality tests"""

    def setUp(self):
        """Initialize test environment"""
        with patch('docker.from_env'):
            self.healer = AutoHealer()

    def test_basic_healing(self):
        """Test basic healing functionality"""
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
        
        # Test healing action
        self.healer.process_prediction(test_prediction)
        
        # Verify container restart was attempted
        mock_container.restart.assert_called_once_with(timeout=10)

    def test_cooldown_period(self):
        """Test cooldown period between healing actions"""
        container_name = 'test-container'
        container_id = 'test123'
        health_status = 'critical'

        # Mock the docker client
        mock_container = Mock()
        mock_container.restart = Mock(return_value=None)
        self.healer.docker_client.containers.get = Mock(return_value=mock_container)

        # First attempt should work
        result1 = self.healer.restart_container(container_name, container_id, health_status)
        self.assertTrue(result1)

        # Immediate second attempt should be blocked by cooldown
        result2 = self.healer.restart_container(container_name, container_id, health_status)
        self.assertFalse(result2)

    def test_restart_limits(self):
        """Test maximum restart attempts"""
        from datetime import datetime, timedelta
        
        container_name = 'test-container'
        container_id = 'test123'
        health_status = 'critical'

        # Mock the docker client
        mock_container = Mock()
        mock_container.restart = Mock(return_value=None)
        self.healer.docker_client.containers.get = Mock(return_value=mock_container)

        # Simulate reaching the max restart limit by manually incrementing the counter
        # First 3 restarts succeed
        for i in range(3):
            # Clear cooldown for this attempt by backdating the last action time
            if container_name in self.healer.last_action_time:
                self.healer.last_action_time[container_name] = datetime.now() - timedelta(seconds=150)
            
            result = self.healer.restart_container(container_name, container_id, health_status)
            self.assertTrue(result, f"Restart attempt {i+1} should succeed")
        
        # Clear cooldown once more for the final attempt
        self.healer.last_action_time[container_name] = datetime.now() - timedelta(seconds=150)
        
        # 4th attempt should be blocked by max restart limit
        result = self.healer.restart_container(container_name, container_id, health_status)
        self.assertFalse(result, "Fourth restart attempt should be blocked by max limit")

if __name__ == '__main__':
    unittest.main()
