#!/usr/bin/env python3
"""
Auto-Healing Controller
Automatically remediate container health issues based on ML predictions
"""

import docker
import logging
import time
import json
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AutoHealer:
    """Automatic container healing controller"""
    
    def __init__(self, 
                 action_log='data/healing_actions.jsonl',
                 cooldown_seconds=120,
                 max_restart_attempts=3):
        """
        Initialize auto-healer
        
        Args:
            action_log: Path to log healing actions
            cooldown_seconds: Minimum time between actions on same container
            max_restart_attempts: Max restarts before escalating to admin
        """
        self.docker_client = docker.from_env()
        self.action_log = Path(action_log)
        self.cooldown_seconds = cooldown_seconds
        self.max_restart_attempts = max_restart_attempts
        
        # Track healing history
        self.last_action_time = {}  # {container_name: datetime}
        self.restart_count = defaultdict(int)  # {container_name: count}
        self.action_history = []
        
        logger.info(f"AutoHealer initialized in LIVE MODE")
        logger.info(f"Cooldown period: {cooldown_seconds}s")
        logger.info(f"Max restart attempts: {max_restart_attempts}")
    
    def can_take_action(self, container_name):
        """Check if action is allowed (respects cooldown)"""
        if container_name not in self.last_action_time:
            return True
        
        elapsed = (datetime.now() - self.last_action_time[container_name]).total_seconds()
        return elapsed >= self.cooldown_seconds
    
    def log_action(self, container_name, container_id, health_status, action, success, reason):
        """Log healing action"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'container_name': container_name,
            'container_id': container_id,
            'health_status': health_status,
            'action': action,
            'success': success,
            'reason': reason
        }
        
        # Append to JSONL
        with open(self.action_log, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
        
        self.action_history.append(log_entry)
        
        # Update tracking
        if success:
            self.last_action_time[container_name] = datetime.now()
    
    def restart_container(self, container_name, container_id, health_status):
        """Restart a container"""
        action = "restart"
        
        if not self.can_take_action(container_name):
            reason = f"Cooldown active (wait {self.cooldown_seconds}s between actions)"
            logger.warning(f"⏳ {container_name}: {reason}")
            self.log_action(container_name, container_id, health_status, action, False, reason)
            return False
        
        # Check restart limit
        if self.restart_count[container_name] >= self.max_restart_attempts:
            reason = f"Max restart attempts ({self.max_restart_attempts}) reached. ESCALATING TO ADMIN!"
            logger.error(f"🚨 {container_name}: {reason}")
            self.log_action(container_name, container_id, health_status, action, False, reason)
            # TODO: Send alert to admin (email/Slack)
            return False
        
        try:
            container = self.docker_client.containers.get(container_id)
            container.restart(timeout=10)
            logger.info(f"🔄 Restarted container: {container_name}")
            reason = "Container restarted successfully"
            success = True
            self.restart_count[container_name] += 1
            
            self.log_action(container_name, container_id, health_status, action, success, reason)
            return True
            
        except Exception as e:
            reason = f"Restart failed: {str(e)}"
            logger.error(f"❌ {container_name}: {reason}")
            self.log_action(container_name, container_id, health_status, action, False, reason)
            return False
    
    def scale_resources(self, container_name, container_id, health_status, cpu_increase=0.5, mem_increase_mb=128):
        """Increase container resource limits"""
        action = "scale_resources"
        
        if not self.can_take_action(container_name):
            reason = f"Cooldown active"
            logger.warning(f"⏳ {container_name}: {reason}")
            self.log_action(container_name, container_id, health_status, action, False, reason)
            return False
        
        try:
            container = self.docker_client.containers.get(container_id)
            
            # Update resource limits
            current_mem = container.attrs['HostConfig'].get('Memory', 0)
            new_mem = current_mem + (mem_increase_mb * 1024 * 1024)
            
            container.update(
                cpu_quota=int((1 + cpu_increase) * 100000),  # Increase CPU quota
                mem_limit=new_mem
            )
            
            logger.info(f"📈 Scaled resources: {container_name} "
                      f"(+{cpu_increase} CPU, +{mem_increase_mb}MB RAM)")
            reason = f"Resources scaled: +{cpu_increase} CPU, +{mem_increase_mb}MB RAM"
            success = True
            
            self.log_action(container_name, container_id, health_status, action, success, reason)
            return True
            
        except Exception as e:
            reason = f"Resource scaling failed: {str(e)}"
            logger.error(f"❌ {container_name}: {reason}")
            self.log_action(container_name, container_id, health_status, action, False, reason)
            return False
    
    def monitor_closely(self, container_name, container_id, health_status):
        """Log a warning for containers in recovering state"""
        action = "monitor"
        reason = "Container in recovering state - monitoring closely"
        logger.warning(f"👁️  {container_name}: {reason}")
        self.log_action(container_name, container_id, health_status, action, True, reason)
    
    def process_prediction(self, prediction):
        """
        Process a health prediction and take appropriate action
        
        Args:
            prediction: Dict with container_name, container_id, metrics, prediction
        """
        container_name = prediction['container_name']
        container_id = prediction['container_id']
        health_status = prediction['prediction']['predicted_health']
        confidence = prediction['prediction']['confidence']
        
        # Define healing policies
        if health_status == 'critical':
            logger.error(f"🔴 CRITICAL: {container_name} (confidence: {confidence:.2%})")
            self.restart_container(container_name, container_id, health_status)
            
        elif health_status == 'degraded':
            logger.warning(f"⚠️  DEGRADED: {container_name} (confidence: {confidence:.2%})")
            # Try scaling first, then restart if that fails
            success = self.scale_resources(container_name, container_id, health_status)
            if not success:
                logger.info(f"Scaling failed, attempting restart instead...")
                self.restart_container(container_name, container_id, health_status)
            
        elif health_status == 'recovering':
            logger.info(f"🔄 RECOVERING: {container_name} (confidence: {confidence:.2%})")
            self.monitor_closely(container_name, container_id, health_status)
            
        elif health_status == 'healthy':
            # Reset restart counter on healthy status
            if container_name in self.restart_count:
                self.restart_count[container_name] = 0
            logger.debug(f"✅ HEALTHY: {container_name}")
        
        elif health_status == 'failed':
            logger.error(f"❌ FAILED: {container_name} (confidence: {confidence:.2%})")
            # Container already failed, can't heal - escalate
            reason = "Container in failed state - manual intervention required"
            self.log_action(container_name, container_id, health_status, "escalate", False, reason)
    
    def get_statistics(self):
        """Get healing statistics"""
        total_actions = len(self.action_history)
        successful_actions = sum(1 for a in self.action_history if a['success'])
        
        action_types = defaultdict(int)
        for action in self.action_history:
            action_types[action['action']] += 1
        
        return {
            'total_actions': total_actions,
            'successful_actions': successful_actions,
            'success_rate': successful_actions / total_actions if total_actions > 0 else 0,
            'action_breakdown': dict(action_types),
            'containers_healed': len(self.last_action_time)
        }
    
    def print_summary(self):
        """Print healing summary"""
        stats = self.get_statistics()
        
        logger.info("\n" + "=" * 70)
        logger.info("HEALING SUMMARY")
        logger.info("=" * 70)
        logger.info(f"Total Actions: {stats['total_actions']}")
        logger.info(f"Successful: {stats['successful_actions']}")
        logger.info(f"Success Rate: {stats['success_rate']:.1%}")
        logger.info(f"Containers Healed: {stats['containers_healed']}")
        logger.info(f"\nAction Breakdown:")
        for action, count in stats['action_breakdown'].items():
            logger.info(f"  - {action}: {count}")
        logger.info("=" * 70)


def main():
    """Demo of auto-healer (requires live predictor running)"""
    logger.info("AutoHealer standalone mode")
    logger.info("In production, this runs integrated with LiveHealthPredictor")
    logger.info("\nUse: python healing/integrated_system.py to run the full system")


if __name__ == "__main__":
    main()
