# Self-Healing System - Testing & Stress Testing Guide

## Overview

This guide shows you how to test your self-healing system with Docker containers and perform stress testing to validate that the healing mechanisms work correctly.

---

## Quick Start

### Step 1: Start the Healing System
```bash
python3 healing/intere.py
```

### Step 2: Start the Dashboard (in another terminal)
```bash
streamlit run dashboard/app.py
```

### Step 3: Run Integration Tests with Stress Testing
```bash
python3 test_healing_system.py
```

---

## Testing Components

### 1. Unit Tests (Already Passing ✅)
Run the unit tests for the core healing logic:
```bash
python3 -m unittest tests.test_basic tests.test_healer -v
```

**Coverage:**
- Basic healing functionality
- Cooldown period enforcement
- Restart limits
- Action permission checking

---

## Integration Testing with Docker Containers

### Running the Integration Tests

The `test_healing_system.py` script creates and tests real Docker containers:

```bash
python3 test_healing_system.py
```

### What It Tests

#### 1. **Stable Container Test**
- Creates a long-running container
- Verifies it stays healthy
- Tests that healing system doesn't interfere with healthy containers

#### 2. **Unstable Container Test**
- Creates a container that randomly crashes
- Monitors auto-restart behavior
- Validates restart policy effectiveness

#### 3. **Resource-Intensive Container Test**
- Creates a container with heavy CPU/memory workload
- Tests system responsiveness under load
- Validates that healing system continues to work

---

## Stress Testing

### CPU Stress Test
Tests the system's response to CPU-intensive workloads:

```bash
python3 -c "
import docker
import time

client = docker.from_env()
container = client.containers.run(
    'python:3.11-slim',
    command='python3 -c \"import time, math; [sum(math.sqrt(i) for i in range(1000000)) for _ in range(60)]\"',
    name='cpu-stress-test',
    detach=True,
    remove=True
)
container.wait()
"
```

### Memory Stress Test
Tests the system's response to memory-intensive workloads:

```bash
python3 -c "
import docker

client = docker.from_env()
container = client.containers.run(
    'python:3.11-slim',
    command='python3 -c \"data = []; [data.append(bytearray(50*1024*1024)) for _ in range(10)]\"',
    name='memory-stress-test',
    detach=True,
    remove=True
)
container.wait()
"
```

### I/O Stress Test
Tests the system's response to I/O-intensive operations:

```bash
python3 -c "
import docker

client = docker.from_env()
container = client.containers.run(
    'alpine:latest',
    command='sh -c \"dd if=/dev/zero of=/tmp/test bs=1M count=100; sync\"',
    name='io-stress-test',
    detach=True,
    remove=True
)
container.wait()
"
```

---

## Manual Testing Workflow

### 1. Monitor Dashboard
Access the Streamlit dashboard:
```
http://localhost:8501
```

You'll see:
- Real-time container health status
- Healing action logs
- System statistics

### 2. Trigger Container Failures
Manually cause a container to fail and observe healing:

```bash
# Stop a container
docker stop test-container-name

# Or kill a process inside
docker exec test-container-name kill -9 1

# Watch the healing system automatically restart it
```

### 3. Verify Healing Actions
Check the healing logs:
```bash
tail -f data/healing_actions.jsonl
```

---

## Expected Behavior

### When Healing Works ✅

1. **Container Fails**
   - Container stops unexpectedly
   - Health check reports degraded/critical

2. **Healing System Detects**
   - ML predictor detects poor health
   - Triggers healing action

3. **System Heals**
   - Container is restarted
   - Resources are scaled if needed
   - Action is logged

4. **Recovery**
   - Container comes back online
   - Health check passes
   - Dashboard shows recovery

### Cooldown Period
- First restart: ✅ Succeeds
- Immediate second restart: ❌ Blocked (120s cooldown)
- After 120s: ✅ Can restart again

### Max Restart Attempts
- Restarts 1-3: ✅ Allowed
- Restart 4+: ❌ Escalate to admin

---

## Performance Metrics

Monitor these during testing:

| Metric | Expected | Tool |
|--------|----------|------|
| Healing Detection Time | < 30s | Dashboard logs |
| Recovery Time | < 10s | Docker inspect |
| CPU Usage | < 2% | Dashboard stats |
| Memory Usage | < 500MB | Dashboard stats |
| False Positives | < 5% | Healing logs |

---

## Troubleshooting

### Containers Not Starting
```bash
# Check Docker daemon
docker ps

# Check logs
docker logs container-name

# Verify network
docker network ls
```

### Healing Not Triggered
```bash
# Check if healing system is running
ps aux | grep intere.py

# Check healing logs
tail -f data/healing_actions.jsonl

# Verify ML predictor is working
python3 healing/live_predictor.py
```

### Dashboard Not Showing Updates
```bash
# Restart Streamlit
streamlit run dashboard/app.py --logger.level=debug

# Check data file exists
ls -la data/healing_actions.jsonl
```

---

## Advanced Testing

### Custom Stress Profile
Create a custom stress test:

```python
import subprocess
import time

# Your custom stress
processes = []
for i in range(5):
    p = subprocess.Popen(['stress', '--cpu', '1', '--timeout', '60s'])
    processes.append(p)

# Monitor healing
time.sleep(120)

# Cleanup
for p in processes:
    p.terminate()
```

### Load Testing with Docker Swarm
For large-scale testing:

```bash
# Initialize Swarm
docker swarm init

# Deploy services
docker stack deploy -c docker-stack.yml app

# Monitor
docker service ls
```

---

## Test Results Interpretation

### Successful Healing ✅
```
2025-11-04 10:15:32 - INFO - 🔴 CRITICAL: container-name (confidence: 95.00%)
2025-11-04 10:15:33 - INFO - 🔄 Restarted container: container-name
2025-11-04 10:15:45 - INFO - ✅ HEALTHY: container-name
```

### Cooldown Block ✅
```
2025-11-04 10:15:35 - WARNING - ⏳ container-name: Cooldown active (wait 120s between actions)
```

### Max Restart Reached ✅
```
2025-11-04 10:17:00 - ERROR - 🚨 container-name: Max restart attempts (3) reached. ESCALATING TO ADMIN!
```

---

## Integration Test Script Features

The `test_healing_system.py` script provides:

✅ **Automatic Setup**
- Creates test network
- Deploys test containers
- Configures resource limits

✅ **Comprehensive Testing**
- Stability testing
- Crash recovery testing
- Resource stress testing

✅ **Real-time Monitoring**
- Container status tracking
- Health log monitoring
- Performance metrics

✅ **Automatic Cleanup**
- Removes test containers
- Cleans up network
- No leftover resources

---

## Next Steps

1. **Run Unit Tests**
   ```bash
   python3 -m unittest discover -s tests -p "test_*.py" -v
   ```

2. **Start Healing System**
   ```bash
   python3 healing/intere.py
   ```

3. **Start Dashboard**
   ```bash
   streamlit run dashboard/app.py
   ```

4. **Run Integration Tests**
   ```bash
   python3 test_healing_system.py
   ```

5. **Monitor and Verify**
   - Open dashboard at http://localhost:8501
   - Check healing logs in real-time
   - Verify containers are healing automatically

---

## Documentation

- Unit tests: See `tests/test_basic.py` and `tests/test_healer.py`
- Test summary: See `TEST_SUMMARY.md`
- Docker setup: See `docker-compose.yml`
- Healing system: See `healing/auto_healer.py`

---

**Last Updated:** November 4, 2025

For questions or issues, check the logs:
```bash
tail -f data/healing_actions.jsonl
```
