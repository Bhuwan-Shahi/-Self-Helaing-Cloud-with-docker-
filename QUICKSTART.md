# 🚀 Quick Start Guide - Data Collection

## ✅ Setup Complete!

Your data collection environment is ready. Here's what's running:

### 📦 Active Containers:
- **test-web-server** (Nginx) - Web application simulator
- **test-redis-db** (Redis) - Database simulator  
- **test-cpu-worker** (Python) - CPU-intensive workload
- **test-memory-worker** (Python) - Memory-intensive workload
- **test-io-worker** (Alpine) - Disk I/O intensive workload
- **test-unstable-service** (Alpine) - Randomly crashes for failure data

---

## 🎯 Next Steps - Start Collecting Data

### Option 1: Manual Data Collection (Recommended for Learning)

#### Terminal 1: Start Metrics Collection
```bash
source venv/bin/activate
python3 scripts/collect_metrics.py --interval 10
```
This will collect metrics every 10 seconds and save to `data/metrics_log.csv`

#### Terminal 2: Inject Failures Manually
Wait a few minutes to collect baseline data, then try:

```bash
# CPU Stress (2 cores, 60 seconds)
source venv/bin/activate
python3 scripts/inject_failure.py test-cpu-worker --type cpu --cpu-cores 2 --duration 60

# Memory Stress (512MB, 60 seconds)
python3 scripts/inject_failure.py test-memory-worker --type memory --memory-mb 512 --duration 60

# Disk I/O Stress
python3 scripts/inject_failure.py test-io-worker --type disk --disk-mb 200 --duration 60

# Kill container (simulate crash)
python3 scripts/inject_failure.py test-unstable-service --type kill

# Random failure
python3 scripts/inject_failure.py test-cpu-worker --type random --duration 60
```

---

### Option 2: Automated Data Collection (Hands-Free)

#### Terminal 1: Start Metrics Collection
```bash
source venv/bin/activate
python3 scripts/collect_metrics.py --interval 10
```

#### Terminal 2: Run Automated Scenarios
```bash
source venv/bin/activate
python3 scripts/run_scenarios.py --scenario-duration 120 --rest-duration 180
```

This will automatically inject different failures every few minutes.

---

## 📊 Monitoring Your Data

### View Metrics in Real-Time
```bash
# Watch the CSV file grow
watch -n 2 'tail -n 10 data/metrics_log.csv'

# Count records
wc -l data/metrics_log.csv

# Check file size
ls -lh data/metrics_log.csv

# View latest 5 records
tail -n 5 data/metrics_log.csv
```

### Check Container Status
```bash
# All containers
docker-compose ps

# Detailed stats
docker stats --no-stream

# Logs from specific container
docker logs test-cpu-worker --tail 20
```

---

## 🎯 Data Collection Strategy

### Phase 1: Baseline (2-4 hours)
Just run metrics collection with NO failures:
- Captures normal operation patterns
- Establishes baseline CPU, memory, I/O levels

### Phase 2: Light Failures (4-8 hours)
Run automated scenarios with long rest periods:
```bash
python3 scripts/run_scenarios.py --scenario-duration 90 --rest-duration 300
```

### Phase 3: Heavy Failures (4-8 hours)
More aggressive failure injection:
```bash
python3 scripts/run_scenarios.py --scenario-duration 120 --rest-duration 120
```

### Target: 100,000+ Records
- ~10 records per collection interval (6 containers)
- At 10-second intervals: ~600 records/hour
- 24 hours = ~14,400 records
- Run for 3-7 days for best results

---

## 🛑 Stopping & Cleanup

### Stop Metrics Collection
Press `Ctrl+C` in the collector terminal

### Stop Automated Scenarios
Press `Ctrl+C` in the scenarios terminal

### Stop All Containers
```bash
docker-compose down
```

### Keep Containers, Just Stop Them
```bash
docker-compose stop
```

### Restart Containers Later
```bash
docker-compose start
```

---

## 📁 Your Data

**Location:** `data/metrics_log.csv`

**Columns:**
- `timestamp` - When metric was collected
- `container_id` - Container short ID
- `container_name` - Container name
- `image` - Docker image
- `cpu_percent` - CPU usage %
- `memory_usage_mb` - Memory used (MB)
- `memory_limit_mb` - Memory limit (MB)
- `memory_percent` - Memory usage %
- `network_rx_kb` - Network received (KB)
- `network_tx_kb` - Network transmitted (KB)
- `block_read_mb` - Disk read (MB)
- `block_write_mb` - Disk write (MB)
- `pids` - Number of processes
- `status` - running/exited/etc
- `health_status` - healthy/failed/degraded
- `restarts` - Number of restarts
- `uptime_seconds` - Container uptime

---

## 🎓 Tips for Quality Data

1. **Mix workloads**: Don't inject failures constantly - include normal periods
2. **Vary failure types**: CPU, memory, disk, network, crashes
3. **Let it run**: The longer you collect, the better your model will be
4. **Check periodically**: Make sure collection is still running
5. **Label your data**: Note when you start/stop failures in a separate log

---

## ❓ Troubleshooting

### "No module named 'docker'"
```bash
source venv/bin/activate
```

### Containers keep restarting
```bash
docker logs <container-name>
# This is expected for test-unstable-service
```

### CSV file not created
```bash
# Check if collector is running
ps aux | grep collect_metrics

# Check permissions
ls -l data/
```

### High CPU on your machine
```bash
# Reduce number of containers or resource limits
docker-compose down
# Edit docker-compose.yml to lower resource limits
docker-compose up -d
```

---

## 🚀 What's Next?

After collecting data for 1-7 days:
1. ✅ Data preprocessing and exploration
2. ✅ Feature engineering (rolling averages, deltas)
3. ✅ Train anomaly detection model
4. ✅ Build healing controller
5. ✅ Deploy self-healing system

**Happy Data Collecting! 📊🎉**
