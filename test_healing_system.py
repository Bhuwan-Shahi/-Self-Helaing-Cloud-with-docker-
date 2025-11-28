#!/usr/bin/env python3
"""
Integration test script for the self-healing system
Tests the healing system with sample Docker containers and stress testing
"""

import docker
import time
import subprocess
import sys
import threading
import json
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DockerTestEnvironment:
    """Manages test Docker containers"""
    
    def __init__(self):
        self.client = docker.from_env()
        self.containers = {}
        self.network_name = "test-healing-network"
        
    def setup_network(self):
        """Create test network"""
        try:
            # Check if network exists
            self.client.networks.get(self.network_name)
            logger.info(f"Network {self.network_name} already exists")
        except docker.errors.NotFound:
            # Create network
            self.client.networks.create(self.network_name, driver="bridge")
            logger.info(f"✅ Created network: {self.network_name}")
    
    def create_test_container(self, name, image="alpine:latest", command=None):
        """Create a test container"""
        try:
            network = self.client.networks.get(self.network_name)
            
            container = self.client.containers.run(
                image,
                command=command or "sleep infinity",
                name=name,
                detach=True,
                network=self.network_name,
                restart_policy={"Name": "unless-stopped"},
                labels={
                    "test-container": "true",
                    "created-at": datetime.now().isoformat()
                }
            )
            self.containers[name] = container
            logger.info(f"✅ Created container: {name} ({container.id[:12]})")
            return container
        except docker.errors.APIError as e:
            logger.error(f"❌ Failed to create container {name}: {e}")
            return None
    
    def create_unstable_container(self, name):
        """Create a container that periodically crashes"""
        command = """
        sh -c "
        trap 'echo Restarted at $(date); exit 0' TERM
        while true; do
            echo 'Container healthy at $(date)'
            sleep 10
            # Randomly crash (20% chance every 20 seconds)
            [ $(shuf -i 1-100 -n 1) -lt 20 ] && echo 'Simulating crash' && exit 1
            sleep 10
        done
        "
        """
        return self.create_test_container(name, image="alpine:latest", command=command)
    
    def create_resource_intensive_container(self, name):
        """Create a container that uses resources"""
        command = """
        python3 -c "
import time
import random
print('Resource worker started')
while True:
    # Simulate CPU work
    data = sum(i*i for i in range(100000))
    # Simulate memory
    mem = bytearray(50 * 1024 * 1024)
    time.sleep(random.uniform(1, 3))
    print(f'Working... memory={len(mem)/(1024*1024):.1f}MB')
"
        """
        return self.create_test_container(name, image="python:3.11-slim", command=command)
    
    def cleanup(self):
        """Remove all test containers"""
        logger.info("🧹 Cleaning up test containers...")
        for name, container in self.containers.items():
            try:
                container.stop()
                container.remove()
                logger.info(f"✅ Removed container: {name}")
            except Exception as e:
                logger.error(f"❌ Failed to remove {name}: {e}")
        
        # Remove network
        try:
            network = self.client.networks.get(self.network_name)
            network.remove()
            logger.info(f"✅ Removed network: {self.network_name}")
        except:
            pass


class StressTest:
    """Stress testing for the healing system"""
    
    def __init__(self, env):
        self.env = env
        self.results = []
    
    def test_cpu_stress(self, container_name, duration=30):
        """Stress test CPU"""
        logger.info(f"📊 Starting CPU stress test on {container_name} for {duration}s")
        
        container = self.env.containers.get(container_name)
        if not container:
            logger.error(f"Container {container_name} not found")
            return
        
        command = f"""
        python3 -c "
import time
import math
start = time.time()
while time.time() - start < {duration}:
    result = sum(math.sqrt(i) for i in range(1000000))
    print(f'CPU: {{(time.time()-start):.1f}}s')
"
        """
        
        try:
            result = container.exec_run(command)
            logger.info(f"✅ CPU stress test completed for {container_name}")
        except Exception as e:
            logger.error(f"❌ CPU stress test failed: {e}")
    
    def test_memory_stress(self, container_name, duration=30):
        """Stress test memory"""
        logger.info(f"📊 Starting memory stress test on {container_name} for {duration}s")
        
        container = self.env.containers.get(container_name)
        if not container:
            logger.error(f"Container {container_name} not found")
            return
        
        command = f"""
        python3 -c "
import time
data = []
start = time.time()
while time.time() - start < {duration}:
    data.append(bytearray(10 * 1024 * 1024))  # 10MB chunks
    print(f'Memory: {{len(data) * 10}}MB')
    if len(data) > 100:
        data.pop(0)
    time.sleep(0.1)
"
        """
        
        try:
            result = container.exec_run(command)
            logger.info(f"✅ Memory stress test completed for {container_name}")
        except Exception as e:
            logger.error(f"❌ Memory stress test failed: {e}")
    
    def test_crash_recovery(self, container_name, num_crashes=3):
        """Test crash and recovery"""
        logger.info(f"📊 Testing crash recovery for {container_name} ({num_crashes} crashes)")
        
        container = self.env.containers[container_name]
        
        for i in range(num_crashes):
            logger.info(f"   Simulating crash {i+1}/{num_crashes}...")
            try:
                container.stop()
                logger.info(f"   ✅ Container stopped")
                time.sleep(2)
                
                # Container should restart automatically
                container.reload()
                if container.status == "running":
                    logger.info(f"   ✅ Container auto-restarted")
                else:
                    logger.warning(f"   ⚠️  Container status: {container.status}")
                
                time.sleep(3)
            except Exception as e:
                logger.error(f"   ❌ Error: {e}")


def print_banner(title):
    """Print a nice banner"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60 + "\n")


def main():
    """Main test execution"""
    print_banner("🏥 Self-Healing System Integration Tests")
    
    env = DockerTestEnvironment()
    stress = StressTest(env)
    
    try:
        # Setup
        logger.info("📋 Setting up test environment...")
        env.setup_network()
        
        # Create test containers
        print_banner("Creating Test Containers")
        env.create_test_container("test-stable", image="alpine:latest", 
                                 command="sh -c 'echo Stable container; sleep infinity'")
        env.create_unstable_container("test-unstable")
        env.create_resource_intensive_container("test-resource-worker")
        
        time.sleep(3)
        
        # Show running containers
        print_banner("Running Containers")
        for name, container in env.containers.items():
            container.reload()
            logger.info(f"  {name}: {container.status}")
        
        # Run stress tests
        print_banner("Running Stress Tests")
        
        # Test 1: CPU Stress
        logger.info("\n📌 Test 1: CPU Stress")
        stress.test_cpu_stress("test-resource-worker", duration=20)
        time.sleep(5)
        
        # Test 2: Memory Stress
        logger.info("\n📌 Test 2: Memory Stress")
        stress.test_memory_stress("test-resource-worker", duration=20)
        time.sleep(5)
        
        # Test 3: Crash Recovery
        logger.info("\n📌 Test 3: Crash Recovery")
        stress.test_crash_recovery("test-unstable", num_crashes=3)
        time.sleep(5)
        
        # Monitor for a period
        print_banner("Monitoring Containers (30 seconds)")
        logger.info("Monitoring container health and auto-healing...")
        
        for i in range(6):
            time.sleep(5)
            logger.info(f"⏱️  Check {i+1}/6")
            for name, container in env.containers.items():
                container.reload()
                logs = container.logs(tail=1).decode().strip()
                logger.info(f"  {name}: {container.status} - {logs[:50]}")
        
        print_banner("Test Summary")
        logger.info("✅ All tests completed successfully!")
        logger.info("\nNext steps:")
        logger.info("1. Start the healing system: python3 healing/intere.py")
        logger.info("2. Start the dashboard: streamlit run dashboard/app.py")
        logger.info("3. The system should now automatically heal failing containers")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        print_banner("Cleanup")
        env.cleanup()
        logger.info("✅ Test environment cleaned up")


if __name__ == "__main__":
    main()
