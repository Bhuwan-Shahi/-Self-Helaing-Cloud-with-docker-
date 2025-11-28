# Self-Healing Dashboard

A modern web-based interface for monitoring and controlling the self-healing cloud infrastructure system.

## 🎨 Features

### 📊 Overview Tab
- **Real-time Metrics**: Total containers, issues detected, healing actions, average confidence
- **Container Status Table**: Live status of all Docker containers
- **Recent Predictions**: Last 10 ML predictions with health status

### 🔍 Live Monitoring Tab
- **CPU Usage Chart**: Real-time CPU monitoring for all containers
- **Memory Usage Chart**: Real-time memory tracking with degraded thresholds
- **Restart Count Chart**: Visual representation of container restart patterns
- **5-minute rolling window**: Focus on recent activity

### ⚡ Healing Actions Tab
- **Action Summary**: Total actions, success rate, most common action
- **Action Type Distribution**: Pie chart showing restart vs scale vs monitor
- **Success Rate Visualization**: Success/failure breakdown
- **Action Timeline**: Last 20 healing actions with timestamps and reasons

### 📈 Analytics Tab
- **Health Status Distribution**: Bar chart showing healthy/degraded/critical/recovering counts
- **Prediction Confidence Distribution**: Histogram of ML model confidence scores
- **Container Health Trends**: Line chart showing health score over time
- **Container Statistics Table**: Per-container CPU, memory, and restart statistics

### 🎯 Model Info Tab
- **Model Details**: Algorithm, parameters, performance metrics
- **Healing Policies**: Table showing action taken for each health status
- **Safety Features**: Cooldown periods, max restart attempts
- **Model Visualizations**: All 5 generated figures (ROC, confusion matrix, etc.)

## 🚀 Quick Start

### Start Dashboard
```bash
# Simple way
./start_dashboard.sh

# Manual way
source venv/bin/activate
streamlit run dashboard/app.py
```

### Access
Open browser to: **http://localhost:8501**

## ⚙️ Dashboard Controls

### Sidebar Controls
- **System Status**: View if system is active or paused
- **Operation Mode**: Switch between Dry-Run (safe) and Live (production)
- **Settings**:
  - Prediction Interval: 1-30 seconds (default: 5s)
  - Cooldown Period: 30-300 seconds (default: 120s)
  - Max Restart Attempts: 1-10 (default: 3)
- **Quick Actions**:
  - Start Self-Healing
  - Stop System
  - Clear Logs

### Auto-Refresh
- Dashboard auto-refreshes every 5 seconds
- Shows real-time data without manual refresh
- Updates all charts and metrics automatically

## 📊 Dashboard Tabs

### 1. Overview
Primary dashboard showing key metrics and container status

### 2. Live Monitoring
Real-time charts for CPU, memory, and restart tracking

### 3. Healing Actions
Complete history of all healing actions taken by the system

### 4. Analytics
Advanced analytics with health distributions and trends

### 5. Model Info
ML model details and visualizations

## 🎨 Visual Elements

### Color Coding
- 🟢 **Healthy**: Green (#10b981)
- 🟡 **Degraded**: Orange (#f59e0b)
- 🔴 **Critical**: Red (#ef4444)
- 🔵 **Recovering**: Blue (#3b82f6)
- ⚫ **Failed**: Gray (#6b7280)

### Charts
- **Line Charts**: CPU/memory trends over time
- **Bar Charts**: Health distribution, restart counts
- **Pie Charts**: Action types, success rates
- **Histograms**: Confidence distribution

## 🔧 Technical Details

### Requirements
- streamlit
- plotly
- streamlit-autorefresh
- docker (Python SDK)
- pandas
- pathlib

### Data Sources
- `data/predictions.jsonl`: ML predictions log
- `data/healing_actions.jsonl`: Healing actions log
- Docker API: Live container status

### Performance
- Auto-refresh: 5 seconds
- Data retention: Last 500 predictions, last 50 actions
- Chart refresh: Real-time with each refresh cycle

## 🚦 Usage Examples

### Monitor Specific Containers
1. Open dashboard
2. Navigate to "Live Monitoring" tab
3. View CPU/memory charts filtered by container

### Review Healing History
1. Open "Healing Actions" tab
2. View action timeline
3. Check success rate and reasons

### Analyze Trends
1. Open "Analytics" tab
2. View health status distribution
3. Check container-wise statistics

## 🛠️ Troubleshooting

### Dashboard Not Loading
```bash
# Check if Streamlit is installed
pip list | grep streamlit

# Reinstall if needed
pip install streamlit plotly streamlit-autorefresh
```

### No Data Showing
```bash
# Ensure containers are running
docker ps

# Start containers if needed
docker-compose up -d

# Run healing system to generate data
python3 healing/integrated_system.py --dry-run --iterations 10
```

### Port Already in Use
```bash
# Use different port
streamlit run dashboard/app.py --server.port 8502
```

## 📱 Mobile Responsive
Dashboard is responsive and works on:
- Desktop browsers
- Tablets
- Mobile devices (limited features)

## 🎯 Future Enhancements
- [ ] Real-time alerting (Slack/Email)
- [ ] Historical data export (CSV/JSON)
- [ ] Custom time range selection
- [ ] Container filtering controls
- [ ] Dark/Light theme toggle
- [ ] User authentication
- [ ] Multi-user support
- [ ] Custom alert thresholds

## 📝 Notes
- Dashboard is read-only by default
- Control buttons are for demonstration
- To actually control the system, use CLI commands
- Data refreshes automatically every 5 seconds
