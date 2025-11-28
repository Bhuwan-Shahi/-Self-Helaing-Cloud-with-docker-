# Self-Healing Cloud Infrastructure - Data Collection

This project collects real-time metrics from Docker containers to train an AI model for failure prediction and self-healing.

## 📁 Project Structure

```
DataCollection/
├── data/                      # Collected metrics (CSV files)
├── scripts/                   # Collection and injection scripts
│   ├── collect_metrics.py     # Main metrics collector
│   ├── inject_failure.py      # Failure injection tool
│   └── run_scenarios.py       # Automated scenario runner
├── docker-compose.yml         # Test container setup
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Make scripts executable
chmod +x scripts/*.py
```

### 2. Start Test Containers

```bash
# Start all test containers
docker-compose up -d

# Verify containers are running
docker-compose ps
```

This will start 7 test containers:
- **test-web-server**: Nginx web server
- **test-redis-db**: Redis database
- **test-cpu-worker**: CPU-intensive worker
- **test-memory-worker**: Memory-intensive worker
- **test-io-worker**: I/O-intensive worker
- **test-api-service**: Flask API service
- **test-unstable-service**: Randomly crashes (for failure data)

### 3. Start Metrics Collection

```bash
# Start collecting metrics every 10 seconds
python3 scripts/collect_metrics.py --interval 10

# Or with custom settings
python3 scripts/collect_metrics.py --interval 5 --data-dir ./data --csv-file metrics.csv
```

**Metrics collected:**
- CPU usage percentage
- Memory usage and limits
- Network RX/TX (KB)
- Disk I/O (read/write MB)
- Container status and health
- Restart count and uptime

### 4. Inject Failures (Manual)

While metrics collection is running, inject failures in another terminal:

```bash
# CPU stress (2 cores for 60 seconds)
python3 scripts/inject_failure.py test-cpu-worker --type cpu --cpu-cores 2 --duration 60

# Memory stress (512MB for 60 seconds)
python3 scripts/inject_failure.py test-memory-worker --type memory --memory-mb 512 --duration 60

# Disk I/O stress
python3 scripts/inject_failure.py test-io-worker --type disk --disk-mb 100 --duration 60

# Network stress
python3 scripts/inject_failure.py test-web-server --type network --duration 60

# Kill container (simulate crash)
python3 scripts/inject_failure.py test-unstable-service --type kill

# Pause container temporarily
python3 scripts/inject_failure.py test-api-service --type pause --duration 30

# Random failure
python3 scripts/inject_failure.py test-cpu-worker --type random --duration 60
```

### 5. Run Automated Failure Scenarios

For hands-free data collection, run automated scenarios:

```bash
# Run infinite cycles (Ctrl+C to stop)
python3 scripts/run_scenarios.py

# Run specific number of cycles
python3 scripts/run_scenarios.py --cycles 10

# Custom durations
python3 scripts/run_scenarios.py --scenario-duration 120 --rest-duration 180
```

**Recommended for training data:**
- Run scenarios for several hours or days
- Mix normal operation with failure periods
- This creates realistic labeled data

## 📊 Data Output

Metrics are saved to `data/metrics_log.csv` with the following columns:

| Column | Description |
|--------|-------------|
| `timestamp` | ISO format timestamp |
| `container_id` | Short container ID |
| `container_name` | Container name |
| `image` | Docker image name |
| `cpu_percent` | CPU usage percentage |
| `memory_usage_mb` | Memory used (MB) |
| `memory_limit_mb` | Memory limit (MB) |
| `memory_percent` | Memory usage percentage |
| `network_rx_kb` | Network received (KB) |
| `network_tx_kb` | Network transmitted (KB) |
| `block_read_mb` | Disk read (MB) |
| `block_write_mb` | Disk write (MB) |
| `pids` | Number of processes |
| `status` | Container status (running/exited/etc) |
| `health_status` | Health check status |
| `restarts` | Number of restarts |
| `uptime_seconds` | Container uptime |

## 🎯 Data Collection Strategy

### Phase 1: Normal Operation (24-48 hours)
```bash
# Just collect metrics, no failures
docker-compose up -d
python3 scripts/collect_metrics.py --interval 10
```

### Phase 2: Controlled Failures (48-72 hours)
```bash
# Terminal 1: Metrics collection
python3 scripts/collect_metrics.py --interval 10

# Terminal 2: Automated scenarios
python3 scripts/run_scenarios.py --scenario-duration 120 --rest-duration 300
```

### Phase 3: Stress Testing (24 hours)
```bash
# More aggressive scenarios
python3 scripts/run_scenarios.py --scenario-duration 180 --rest-duration 120
```

## 📈 Recommended Collection Timeline

| Day | Activity | Goal |
|-----|----------|------|
| 1-2 | Normal operation | Baseline metrics |
| 3-4 | Light failures (30% time) | Degraded state patterns |
| 5-6 | Heavy failures (50% time) | Failure patterns |
| 7 | Mixed workload | Realistic variation |

**Target:** 500,000+ data points (50,000+ per container minimum)

## 🔧 Troubleshooting

### Docker permission denied
```bash
sudo usermod -aG docker $USER
# Log out and log back in
```

### Containers not starting
```bash
docker-compose down
docker-compose up -d
docker-compose logs
```

### No metrics collected
- Check if containers are running: `docker ps`
- Check Docker daemon is running: `sudo systemctl status docker`
- Verify Python packages: `pip list | grep docker`

### CSV file too large
```bash
# Split the CSV file
split -l 100000 data/metrics_log.csv data/metrics_log_part_

# Or compress it
gzip data/metrics_log.csv
```

## 📦 Next Steps

After collecting data:

1. **Data Analysis**: Explore the CSV file to understand patterns
2. **Feature Engineering**: Create time-series features (rolling averages, deltas)
3. **Model Training**: Train anomaly detection or classification models
4. **Validation**: Test predictions on held-out data

## 🛑 Stopping Everything

```bash
# Stop metrics collection: Ctrl+C in collector terminal
# Stop scenarios: Ctrl+C in scenario terminal

# Stop and remove all test containers
docker-compose down

# Remove containers and volumes
docker-compose down -v
```

## 📝 Notes

- Data is appended to CSV, not overwritten
- Containers automatically restart on failure (unless `docker-compose down`)
- Metrics collection is non-intrusive (minimal overhead)
- All times in logs are in local timezone

## 🤝 Support

For issues or questions, check:
- Docker logs: `docker-compose logs <service-name>`
- Script logs: Check console output
- CSV data: `tail -n 20 data/metrics_log.csv`
