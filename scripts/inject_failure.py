#!/usr/bin/env python3
"""
Failure Injection Scripts
Simulate various failure scenarios for training data collection
"""

import docker
import argparse
import time
import logging
import random
import subprocess
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FailureInjector:
    """Inject various failure scenarios into containers"""
    
    def __init__(self):
        self.client = docker.from_env()
    
    def get_container(self, name_or_id):
        """Get container by name or ID"""
        try:
            return self.client.containers.get(name_or_id)
        except docker.errors.NotFound:
            logger.error(f"Container '{name_or_id}' not found")
            return None
    
    def cpu_stress(self, container_name, duration=60, cores=1):
        """
        Inject CPU stress into a container
        Args:
            container_name: Name or ID of the container
            duration: Duration in seconds
            cores: Number of CPU cores to stress
        """
        container = self.get_container(container_name)
        if not container:
            return
        
        logger.info(f"Injecting CPU stress on {container_name} for {duration}s ({cores} cores)")
        
        # Install stress-ng if not available and run it
        cmd = f"timeout {duration} stress-ng --cpu {cores} --timeout {duration}s --metrics-brief || " \
              f"timeout {duration} sh -c 'for i in $(seq 1 {cores}); do yes > /dev/null & done; sleep {duration}; killall yes'"
        
        try:
            result = container.exec_run(cmd, detach=True)
            logger.info(f"CPU stress initiated on {container_name}")
        except Exception as e:
            logger.error(f"Failed to inject CPU stress: {e}")
    
    def memory_stress(self, container_name, duration=60, memory_mb=512):
        """
        Inject memory stress into a container
        Args:
            container_name: Name or ID of the container
            duration: Duration in seconds
            memory_mb: Amount of memory to consume in MB
        """
        container = self.get_container(container_name)
        if not container:
            return
        
        logger.info(f"Injecting memory stress on {container_name} for {duration}s ({memory_mb}MB)")
        
        # Python one-liner to consume memory
        cmd = f"timeout {duration} python3 -c \"" \
              f"import time; " \
              f"data = bytearray({memory_mb} * 1024 * 1024); " \
              f"time.sleep({duration})\" || " \
              f"timeout {duration} sh -c 'a=(); for i in $(seq 1 {memory_mb}); do a+=($(yes | head -n 1000)); done; sleep {duration}'"
        
        try:
            result = container.exec_run(cmd, detach=True)
            logger.info(f"Memory stress initiated on {container_name}")
        except Exception as e:
            logger.error(f"Failed to inject memory stress: {e}")
    
    def disk_stress(self, container_name, duration=60, size_mb=100):
        """
        Inject disk I/O stress into a container
        Args:
            container_name: Name or ID of the container
            duration: Duration in seconds
            size_mb: Size of file operations in MB
        """
        container = self.get_container(container_name)
        if not container:
            return
        
        logger.info(f"Injecting disk I/O stress on {container_name} for {duration}s ({size_mb}MB)")
        
        cmd = f"timeout {duration} sh -c 'while true; do " \
              f"dd if=/dev/zero of=/tmp/testfile bs=1M count={size_mb} 2>/dev/null; " \
              f"rm -f /tmp/testfile; done'"
        
        try:
            result = container.exec_run(cmd, detach=True)
            logger.info(f"Disk stress initiated on {container_name}")
        except Exception as e:
            logger.error(f"Failed to inject disk stress: {e}")
    
    def network_stress(self, container_name, duration=60):
        """
        Inject network stress into a container
        Args:
            container_name: Name or ID of the container
            duration: Duration in seconds
        """
        container = self.get_container(container_name)
        if not container:
            return
        
        logger.info(f"Injecting network stress on {container_name} for {duration}s")
        
        # Generate network traffic
        cmd = f"timeout {duration} sh -c 'while true; do " \
              f"wget -q -O /dev/null http://example.com 2>/dev/null || " \
              f"curl -s http://example.com > /dev/null 2>&1 || " \
              f"ping -c 1 8.8.8.8 > /dev/null 2>&1; done'"
        
        try:
            result = container.exec_run(cmd, detach=True)
            logger.info(f"Network stress initiated on {container_name}")
        except Exception as e:
            logger.error(f"Failed to inject network stress: {e}")
    
    def kill_container(self, container_name):
        """
        Kill a container to simulate crash
        Args:
            container_name: Name or ID of the container
        """
        container = self.get_container(container_name)
        if not container:
            return
        
        logger.info(f"Killing container {container_name}")
        
        try:
            container.kill()
            logger.info(f"Container {container_name} killed")
        except Exception as e:
            logger.error(f"Failed to kill container: {e}")
    
    def pause_container(self, container_name, duration=30):
        """
        Pause a container temporarily
        Args:
            container_name: Name or ID of the container
            duration: Duration to pause in seconds
        """
        container = self.get_container(container_name)
        if not container:
            return
        
        logger.info(f"Pausing container {container_name} for {duration}s")
        
        try:
            container.pause()
            logger.info(f"Container {container_name} paused")
            time.sleep(duration)
            container.unpause()
            logger.info(f"Container {container_name} unpaused")
        except Exception as e:
            logger.error(f"Failed to pause/unpause container: {e}")
    
    def random_failure(self, container_name, duration=60):
        """
        Inject a random failure scenario
        Args:
            container_name: Name or ID of the container
            duration: Duration in seconds
        """
        failures = [
            ('cpu', lambda: self.cpu_stress(container_name, duration, cores=random.randint(1, 4))),
            ('memory', lambda: self.memory_stress(container_name, duration, memory_mb=random.randint(256, 1024))),
            ('disk', lambda: self.disk_stress(container_name, duration, size_mb=random.randint(50, 200))),
            ('network', lambda: self.network_stress(container_name, duration)),
            ('pause', lambda: self.pause_container(container_name, duration=min(duration, 30)))
        ]
        
        failure_type, failure_func = random.choice(failures)
        logger.info(f"Injecting random failure: {failure_type}")
        failure_func()


def main():
    parser = argparse.ArgumentParser(description='Inject failures into Docker containers')
    parser.add_argument('container', help='Container name or ID')
    parser.add_argument('--type', choices=['cpu', 'memory', 'disk', 'network', 'kill', 'pause', 'random'],
                       default='random', help='Type of failure to inject')
    parser.add_argument('--duration', type=int, default=60,
                       help='Duration in seconds (default: 60)')
    parser.add_argument('--cpu-cores', type=int, default=2,
                       help='Number of CPU cores to stress (default: 2)')
    parser.add_argument('--memory-mb', type=int, default=512,
                       help='Memory to consume in MB (default: 512)')
    parser.add_argument('--disk-mb', type=int, default=100,
                       help='Disk I/O size in MB (default: 100)')
    
    args = parser.parse_args()
    
    injector = FailureInjector()
    
    if args.type == 'cpu':
        injector.cpu_stress(args.container, args.duration, args.cpu_cores)
    elif args.type == 'memory':
        injector.memory_stress(args.container, args.duration, args.memory_mb)
    elif args.type == 'disk':
        injector.disk_stress(args.container, args.duration, args.disk_mb)
    elif args.type == 'network':
        injector.network_stress(args.container, args.duration)
    elif args.type == 'kill':
        injector.kill_container(args.container)
    elif args.type == 'pause':
        injector.pause_container(args.container, args.duration)
    elif args.type == 'random':
        injector.random_failure(args.container, args.duration)


if __name__ == "__main__":
    main()
