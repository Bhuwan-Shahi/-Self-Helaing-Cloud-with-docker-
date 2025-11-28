#!/usr/bin/env python3
"""
Interactive Self-Healing Demo
Shows the system detecting and healing failures in real-time
"""

import docker
import time
import subprocess
import sys
from pathlib import Path

print("=" * 70)
print("SELF-HEALING SYSTEM DEMO")
print("=" * 70)
print()
print("This demo will:")
print("  1. Start the self-healing system")
print("  2. Inject real failures into containers")
print("  3. Show automatic detection and healing")
print()
print("Mode: DRY-RUN (safe - won't actually restart containers)")
print()

input("Press Enter to start...")

# Step 1: Verify containers are running
print("\n" + "=" * 70)
print("STEP 1: Checking container status")
print("=" * 70)

client = docker.from_env()
containers = client.containers.list()

if not containers:
    print("❌ No containers running. Starting test containers...")
    subprocess.run(["docker-compose", "up", "-d"], check=True)
    time.sleep(5)
    containers = client.containers.list()

print(f"✅ Found {len(containers)} running containers:")
for c in containers:
    print(f"   - {c.name}")

time.sleep(2)

# Step 2: Start healing system in background
print("\n" + "=" * 70)
print("STEP 2: Starting self-healing system")
print("=" * 70)

healer_process = subprocess.Popen(
    ["python3", "healing/integrated_system.py", "--dry-run", "--interval", "5"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

print("✅ Self-healing system started (PID: {})".format(healer_process.pid))
print("⏳ Letting it stabilize (10 seconds)...")

# Show initial predictions
for i in range(10):
    line = healer_process.stdout.readline()
    if line:
        print(line.strip())
    time.sleep(1)

# Step 3: Inject failures
print("\n" + "=" * 70)
print("STEP 3: Injecting failures")
print("=" * 70)

failures = [
    {
        'name': 'test-cpu-worker',
        'type': 'CPU Stress',
        'command': 'sh -c "for i in 1 2 3 4 5 6 7 8 9 10; do cat /dev/zero > /dev/null & done"'
    },
    {
        'name': 'test-memory-worker', 
        'type': 'Memory Stress',
        'command': 'python3 -c "import time; a=[]; [a.append(\' \'*10485760) for _ in range(5)]; time.sleep(30)"'
    }
]

print("\n💥 Injecting failures now...\n")

for failure in failures:
    try:
        container = client.containers.get(failure['name'])
        print(f"   Injecting {failure['type']} into {failure['name']}...")
        
        # Run stress in background
        exec_result = container.exec_run(
            failure['command'],
            detach=True
        )
        print(f"   ✅ Stress injected into {failure['name']}")
    except Exception as e:
        print(f"   ⚠️  Could not inject into {failure['name']}: {e}")
    
    time.sleep(3)

print("\n⚠️  Failures are now active!")
print("\n" + "=" * 70)
print("STEP 4: Watching self-healing system detect and heal...")
print("=" * 70)
print("(Showing next 30 seconds of output)\n")

# Show healing detection for 30 seconds
start_time = time.time()
while time.time() - start_time < 30:
    line = healer_process.stdout.readline()
    if line:
        # Highlight important lines
        if any(keyword in line.lower() for keyword in ['critical', 'degraded', 'restart', 'healing']):
            print(">>> " + line.strip())
        else:
            print(line.strip())

# Cleanup
print("\n" + "=" * 70)
print("STEP 5: Cleanup")
print("=" * 70)

print("\n🛑 Stopping self-healing system...")
healer_process.terminate()
healer_process.wait(timeout=5)

print("🧹 Killing stress processes...")
for failure in failures:
    try:
        container = client.containers.get(failure['name'])
        container.exec_run("pkill -9 -f cat", detach=True)
        container.exec_run("pkill -9 -f python3", detach=True)
        print(f"   ✅ Cleaned {failure['name']}")
    except:
        pass

print("\n" + "=" * 70)
print("DEMO COMPLETE!")
print("=" * 70)
print()
print("📊 Results saved to:")
print("   - data/predictions.jsonl (ML predictions)")
print("   - data/healing_actions.jsonl (healing actions)")
print()
print("To view prediction log:")
print("   tail -20 data/predictions.jsonl | jq")
print()
print("To view healing actions:")
print("   tail -20 data/healing_actions.jsonl | jq")
print()
print("To run in LIVE mode (actually heal containers):")
print("   python3 healing/integrated_system.py --live")
print()
