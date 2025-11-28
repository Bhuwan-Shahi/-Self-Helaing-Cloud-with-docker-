#!/usr/bin/env python3
"""
Self-Healing System Web Dashboard
Real-time monitoring and control interface
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import docker
import json
from pathlib import Path
from datetime import datetime, timedelta
import time
from streamlit_autorefresh import st_autorefresh
import sys
sys.path.insert(0, str(Path(__file__).parent))
from container_manager import ContainerManager

# Page config
st.set_page_config(
    page_title="Self-Healing Dashboard",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Auto-refresh every 30 seconds (reduced from 5 for stability)
count = st_autorefresh(interval=30000, limit=None, key="auto_refresh")

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        padding: 1rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
    }
    .healthy { color: #10b981; font-weight: bold; }
    .degraded { color: #f59e0b; font-weight: bold; }
    .critical { color: #ef4444; font-weight: bold; }
    .recovering { color: #3b82f6; font-weight: bold; }
    
    /* Fix faded/blinking text - make all text fully visible */
    .stMarkdown, .stMarkdown p, .stMarkdown li, h1, h2, h3, h4 {
        opacity: 1 !important;
        color: inherit !important;
    }
    
    /* Ensure expanders and containers are fully visible */
    .streamlit-expanderHeader, .streamlit-expanderContent {
        opacity: 1 !important;
    }
    
    /* Remove any transitions that cause blinking */
    * {
        transition: none !important;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<h1 class="main-header">🔧 Self-Healing Cloud Infrastructure</h1>', unsafe_allow_html=True)
st.markdown("---")

# Initialize Docker client
@st.cache_resource
def get_docker_client():
    return docker.from_env()

client = get_docker_client()

# Helper functions
def load_predictions(limit=100):
    """Load recent predictions from JSONL"""
    pred_file = Path('data/predictions.jsonl')
    if not pred_file.exists():
        return pd.DataFrame()
    
    predictions = []
    with open(pred_file, 'r') as f:
        lines = f.readlines()
        for line in lines[-limit:]:
            try:
                predictions.append(json.loads(line))
            except:
                pass
    
    if predictions:
        df = pd.DataFrame(predictions)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    return pd.DataFrame()

def load_healing_actions(limit=50):
    """Load healing actions from JSONL"""
    action_file = Path('data/healing_actions.jsonl')
    if not action_file.exists():
        return pd.DataFrame()
    
    actions = []
    with open(action_file, 'r') as f:
        lines = f.readlines()
        for line in lines[-limit:]:
            try:
                actions.append(json.loads(line))
            except:
                pass
    
    if actions:
        df = pd.DataFrame(actions)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    return pd.DataFrame()

def get_container_status():
    """Get current container status"""
    containers = client.containers.list(all=True)
    
    container_data = []
    for c in containers:
        try:
            c.reload()
            attrs = c.attrs
            state = attrs['State']
            
            container_data.append({
                'name': c.name,
                'id': c.id[:12],
                'status': state.get('Status', 'unknown'),
                'image': c.image.tags[0] if c.image.tags else 'unknown',
                'restarts': attrs.get('RestartCount', 0),
                'running': state.get('Running', False)
            })
        except:
            pass
    
    return pd.DataFrame(container_data)

# Sidebar - Controls
st.sidebar.title("⚙️ Controls")

# System status
system_running = st.sidebar.checkbox("System Running", value=False, disabled=True,
                                     help="Start/stop the self-healing system")

if system_running:
    st.sidebar.success("✅ System Active")
else:
    st.sidebar.warning("⏸️ System Paused")

st.sidebar.markdown("---")

st.sidebar.success("🚀 **LIVE PRODUCTION MODE**")

st.sidebar.markdown("---")

# Settings
st.sidebar.subheader("⚙️ Settings")
prediction_interval = st.sidebar.slider("Prediction Interval (s)", 1, 30, 5)
cooldown_period = st.sidebar.slider("Cooldown Period (s)", 30, 300, 120)
max_restarts = st.sidebar.slider("Max Restart Attempts", 1, 10, 3)

st.sidebar.markdown("---")

# Quick actions
st.sidebar.subheader("🚀 Quick Actions")
if st.sidebar.button("Start Self-Healing", width="stretch"):
    st.sidebar.success("System would start here (demo)")
if st.sidebar.button("Stop System", width="stretch"):
    st.sidebar.warning("System would stop here (demo)")
if st.sidebar.button("Clear Logs", width="stretch"):
    st.sidebar.info("Logs would be cleared (demo)")

# Initialize Container Manager
@st.cache_resource
def get_container_manager():
    return ContainerManager()

container_mgr = get_container_manager()

# Main dashboard - Production Mode
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview", 
    "🔍 Live Monitoring", 
    "⚡ Healing Actions", 
    "🐳 Container Management",
    "ℹ️ System Info"
])

# TAB 1: Overview
with tab1:
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    containers_df = get_container_status()
    predictions_df = load_predictions(limit=500)
    actions_df = load_healing_actions()
    
    with col1:
        st.metric(
            label="🐳 Total Containers",
            value=len(containers_df),
            delta=f"{containers_df['running'].sum()} running"
        )
    
    with col2:
        if not predictions_df.empty:
            critical_count = len(predictions_df[predictions_df['predicted_health'].isin(['critical', 'degraded'])])
            st.metric(
                label="⚠️ Issues Detected",
                value=critical_count,
                delta="Last 500 predictions",
                delta_color="inverse"
            )
        else:
            st.metric(label="⚠️ Issues Detected", value="0")
    
    with col3:
        if not actions_df.empty:
            st.metric(
                label="🔧 Healing Actions",
                value=len(actions_df),
                delta=f"{actions_df['success'].sum()} successful"
            )
        else:
            st.metric(label="🔧 Healing Actions", value="0")
    
    with col4:
        if not predictions_df.empty:
            avg_confidence = predictions_df['confidence'].mean() * 100
            st.metric(
                label="🎯 Avg Confidence",
                value=f"{avg_confidence:.1f}%"
            )
        else:
            st.metric(label="🎯 Avg Confidence", value="N/A")
    
    st.markdown("---")
    
    # Top Containers by CPU (concise summary)
    st.subheader("� Top 5 Containers by CPU")
    
    if not predictions_df.empty:
        latest = predictions_df.sort_values('timestamp').groupby('container_name').tail(1)
        top_cpu = latest.nlargest(5, 'cpu_percent')[['container_name', 'cpu_percent', 'memory_percent', 'predicted_health']]
        
        def health_emoji(h):
            return {'healthy': '🟢', 'degraded': '🟡', 'critical': '🔴', 'recovering': '�', 'failed': '⚫'}.get(h, '⚪')
        
        top_cpu['Health'] = top_cpu['predicted_health'].apply(health_emoji)
        display = top_cpu[['container_name', 'cpu_percent', 'memory_percent', 'Health']].rename(columns={
            'container_name': 'Container', 'cpu_percent': 'CPU %', 'memory_percent': 'Mem %'
        })
        st.dataframe(display, width="stretch", height=220)
    else:
        st.info("Start the predictor to see live metrics: `python3 healing/integrated_system.py`")
    
    st.markdown("---")
    
    # Recent predictions
    st.subheader("🔮 Recent Predictions")
    
    if not predictions_df.empty:
        recent = predictions_df.tail(10).sort_values('timestamp', ascending=False)
        
        # Format display
        def health_badge(health):
            colors = {
                'healthy': '🟢 Healthy',
                'degraded': '🟡 Degraded',
                'critical': '🔴 Critical',
                'recovering': '🔵 Recovering',
                'failed': '⚫ Failed'
            }
            return colors.get(health, health)
        
        display_df = recent[['timestamp', 'container_name', 'predicted_health', 'confidence', 'cpu_percent', 'memory_percent']].copy()
        display_df['predicted_health'] = display_df['predicted_health'].apply(health_badge)
        display_df['confidence'] = display_df['confidence'].apply(lambda x: f"{x*100:.1f}%")
        display_df['timestamp'] = display_df['timestamp'].dt.strftime('%H:%M:%S')
        
        st.dataframe(
            display_df.rename(columns={
                'timestamp': 'Time',
                'container_name': 'Container',
                'predicted_health': 'Health Status',
                'confidence': 'Confidence',
                'cpu_percent': 'CPU %',
                'memory_percent': 'Memory %'
            }),
            width="stretch"
        )
    else:
        st.info("No predictions yet. System is not running.")

# TAB 2: Live Monitoring
with tab2:
    st.subheader("📡 Real-Time Container Health")
    
    if not predictions_df.empty:
        # Filter last 30 minutes (increased from 5 minutes for better visibility)
        recent_time = datetime.now() - timedelta(minutes=30)
        recent_preds = predictions_df[predictions_df['timestamp'] > recent_time]
        
        if not recent_preds.empty:
            # CPU Usage Chart
            col1, col2 = st.columns(2)
            
            with col1:
                fig_cpu = px.line(
                    recent_preds,
                    x='timestamp',
                    y='cpu_percent',
                    color='container_name',
                    title='CPU Usage (Last 30 min)',
                    labels={'cpu_percent': 'CPU %', 'timestamp': 'Time'}
                )
                fig_cpu.add_hline(y=70, line_dash="dash", line_color="orange", 
                                 annotation_text="Degraded Threshold")
                fig_cpu.update_layout(height=400)
                st.plotly_chart(fig_cpu, width="stretch")
            
            with col2:
                fig_mem = px.line(
                    recent_preds,
                    x='timestamp',
                    y='memory_percent',
                    color='container_name',
                    title='Memory Usage (Last 30 min)',
                    labels={'memory_percent': 'Memory %', 'timestamp': 'Time'}
                )
                fig_mem.add_hline(y=80, line_dash="dash", line_color="orange",
                                 annotation_text="Degraded Threshold")
                fig_mem.update_layout(height=400)
                st.plotly_chart(fig_mem, width="stretch")
            
            # Restart Count
            restart_data = recent_preds.groupby('container_name')['restarts'].max().reset_index()
            fig_restart = px.bar(
                restart_data,
                x='container_name',
                y='restarts',
                title='Container Restart Counts',
                labels={'container_name': 'Container', 'restarts': 'Restart Count'},
                color='restarts',
                color_continuous_scale='Reds'
            )
            fig_restart.update_layout(height=350)
            st.plotly_chart(fig_restart, width="stretch")
        else:
            st.warning("⏳ No predictions in the last 30 minutes. Start the healing system: `python3 healing/integrated_system.py`")
    else:
        st.info("📊 Start the system to see live monitoring data: `python3 healing/integrated_system.py`")

# TAB 3: Healing Actions
with tab3:
    st.subheader("⚡ Healing Action History")
    
    if not actions_df.empty:
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Actions", len(actions_df))
        with col2:
            success_rate = (actions_df['success'].sum() / len(actions_df)) * 100
            st.metric("Success Rate", f"{success_rate:.1f}%")
        with col3:
            action_types = actions_df['action'].value_counts()
            most_common = action_types.index[0] if len(action_types) > 0 else "N/A"
            st.metric("Most Common", most_common)
        
        st.markdown("---")
        
        # Action breakdown
        col1, col2 = st.columns(2)
        
        with col1:
            # Action type distribution
            action_counts = actions_df['action'].value_counts().reset_index()
            action_counts.columns = ['action', 'count']
            
            fig_actions = px.pie(
                action_counts,
                values='count',
                names='action',
                title='Action Type Distribution',
                color_discrete_sequence=px.colors.sequential.RdBu
            )
            st.plotly_chart(fig_actions, width="stretch")
        
        with col2:
            # Success/Failure
            success_counts = actions_df['success'].value_counts().reset_index()
            success_counts.columns = ['success', 'count']
            success_counts['success'] = success_counts['success'].map({True: 'Success', False: 'Failed'})
            
            fig_success = px.pie(
                success_counts,
                values='count',
                names='success',
                title='Action Success Rate',
                color='success',
                color_discrete_map={'Success': '#10b981', 'Failed': '#ef4444'}
            )
            st.plotly_chart(fig_success, width="stretch")
        
        st.markdown("---")
        
        # Action timeline
        st.subheader("📅 Action Timeline")
        
        actions_display = actions_df.sort_values('timestamp', ascending=False).head(20)
        
        # Format for display
        def format_action(row):
            icon = "✅" if row['success'] else "❌"
            return f"{icon} {row['action']}"
        
        actions_display['Action'] = actions_display.apply(format_action, axis=1)
        actions_display['Time'] = actions_display['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
        
        st.dataframe(
            actions_display[['Time', 'container_name', 'health_status', 'Action', 'reason']].rename(columns={
                'container_name': 'Container',
                'health_status': 'Health Status',
                'reason': 'Reason'
            }),
            width="stretch",
            height=400
        )
    else:
        st.info("No healing actions recorded yet")

# TAB 4: Container Management
with tab4:
    st.subheader("🐳 Container Management")
    
    # Create two columns for layout
    mgmt_col1, mgmt_col2 = st.columns([2, 1])
    
    with mgmt_col1:
        st.markdown("### Running Containers")
        
        # Get all containers
        all_containers = container_mgr.list_containers(all_containers=True)
        
        if all_containers:
            for container in all_containers:
                with st.expander(f"{'🟢' if container['running'] else '🔴'} {container['name']}", expanded=False):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write(f"**Image:** {container['image']}")
                        st.write(f"**Status:** {container['status']}")
                        st.write(f"**ID:** `{container['id']}`")
                    
                    with col2:
                        st.write(f"**Restarts:** {container['restarts']}")
                        st.write(f"**Ports:** {container['ports']}")
                    
                    with col3:
                        # Container actions
                        if container['running']:
                            if st.button(f"⏸️ Stop", key=f"stop_{container['name']}"):
                                success, msg = container_mgr.stop_container(container['name'])
                                if success:
                                    st.success(msg)
                                else:
                                    st.error(msg)
                                st.rerun()
                            
                            if st.button(f"🔄 Restart", key=f"restart_{container['name']}"):
                                success, msg = container_mgr.restart_container(container['name'])
                                if success:
                                    st.success(msg)
                                else:
                                    st.error(msg)
                                st.rerun()
                        else:
                            if st.button(f"▶️ Start", key=f"start_{container['name']}"):
                                success, msg = container_mgr.start_container(container['name'])
                                if success:
                                    st.success(msg)
                                else:
                                    st.error(msg)
                                st.rerun()
                        
                        if st.button(f"🗑️ Remove", key=f"remove_{container['name']}"):
                            success, msg = container_mgr.remove_container(container['name'], force=True)
                            if success:
                                st.success(msg)
                            else:
                                st.error(msg)
                            st.rerun()
                    
                    # Container stats
                    if container['running']:
                        success, stats = container_mgr.get_stats(container['name'])
                        if success:
                            stat_col1, stat_col2, stat_col3 = st.columns(3)
                            with stat_col1:
                                st.metric("CPU", f"{stats['cpu_percent']:.1f}%")
                            with stat_col2:
                                st.metric("Memory", f"{stats['memory_percent']:.1f}%")
                            with stat_col3:
                                st.metric("PIDs", stats['pids'])
                    
                    # View logs button
                    if st.button(f"📋 View Logs", key=f"logs_{container['name']}"):
                        success, logs = container_mgr.get_container_logs(container['name'], tail=100)
                        if success:
                            st.code(logs, language="log")
                        else:
                            st.error(logs)
        else:
            st.info("No containers found")
    
    with mgmt_col2:
        st.markdown("### Create New Container")
        
        with st.form("create_container_form"):
            st.markdown("#### Basic Settings")
            
            # Image selection
            available_images = container_mgr.list_images()
            image_options = []
            for img in available_images:
                for tag in img['tags']:
                    if tag != '<none>':
                        image_options.append(tag)
            
            # Common images
            common_images = [
                "nginx:alpine",
                "redis:alpine", 
                "python:3.11-slim",
                "alpine:latest",
                "ubuntu:latest",
                "postgres:alpine",
                "mysql:latest",
                "node:alpine"
            ]
            
            image = st.selectbox(
                "Image",
                options=common_images + image_options,
                help="Select a Docker image or type a custom one"
            )
            
            custom_image = st.text_input("Or enter custom image", placeholder="e.g., myapp:latest")
            if custom_image:
                image = custom_image
            
            container_name = st.text_input(
                "Container Name",
                placeholder="my-container",
                help="Unique name for the container"
            )
            
            command = st.text_input(
                "Command (optional)",
                placeholder="e.g., /bin/sh -c 'sleep 3600'",
                help="Override default command"
            )
            
            st.markdown("#### Resource Limits")
            
            col1, col2 = st.columns(2)
            with col1:
                cpu_limit = st.number_input(
                    "CPU Limit",
                    min_value=0.1,
                    max_value=8.0,
                    value=1.0,
                    step=0.1,
                    help="CPU cores"
                )
            
            with col2:
                memory_limit = st.selectbox(
                    "Memory Limit",
                    options=["64m", "128m", "256m", "512m", "1g", "2g", "4g"],
                    index=3
                )
            
            st.markdown("#### Environment Variables")
            env_vars = st.text_area(
                "Environment (one per line)",
                placeholder="KEY1=value1\nKEY2=value2",
                help="Format: KEY=VALUE, one per line"
            )
            
            st.markdown("#### Port Mapping")
            port_mapping = st.text_input(
                "Port Mapping (optional)",
                placeholder="8080:80",
                help="Format: host_port:container_port"
            )
            
            submit = st.form_submit_button("🚀 Create & Start Container", width="stretch")
            
            if submit:
                if not container_name:
                    st.error("Please provide a container name")
                else:
                    # Parse environment variables
                    env_dict = {}
                    if env_vars:
                        for line in env_vars.strip().split('\n'):
                            if '=' in line:
                                key, value = line.split('=', 1)
                                env_dict[key.strip()] = value.strip()
                    
                    # Parse port mapping
                    ports_dict = {}
                    if port_mapping and ':' in port_mapping:
                        host_port, container_port = port_mapping.split(':', 1)
                        ports_dict = {container_port.strip(): host_port.strip()}
                    
                    # Create container
                    with st.spinner(f"Creating container {container_name}..."):
                        success, msg = container_mgr.create_container(
                            image=image,
                            name=container_name,
                            command=command if command else None,
                            environment=env_dict if env_dict else None,
                            ports=ports_dict if ports_dict else None,
                            cpu_limit=cpu_limit,
                            memory_limit=memory_limit
                        )
                    
                    if success:
                        st.success(msg)
                        st.balloons()
                        time.sleep(2)
                        st.rerun()
                    else:
                        st.error(msg)
        
        st.markdown("---")
        
        st.markdown("### Quick Actions")
        
        if st.button("🔄 Refresh Container List", width="stretch"):
            st.rerun()
        
        if st.button("🧹 Remove All Stopped", width="stretch"):
            removed_count = 0
            for container in all_containers:
                if not container['running']:
                    success, _ = container_mgr.remove_container(container['name'], force=True)
                    if success:
                        removed_count += 1
            st.success(f"Removed {removed_count} stopped container(s)")
            st.rerun()
        
        st.markdown("---")
        
        st.markdown("### Available Images")
        images_df = pd.DataFrame(available_images)
        if not images_df.empty:
            st.dataframe(images_df[['tags', 'size']], width="stretch", height=200)
        else:
            st.info("No images available")

# TAB 5: System Info
with tab5:
    st.subheader("ℹ️ System Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### 🎯 ML Model
        - **Algorithm**: Random Forest
        - **Accuracy**: 95.31% (test)
        - **Features**: 15 engineered metrics
        - **Training Data**: 30,777 records
        """)
    
    with col2:
        st.markdown("""
        ### ⚡ Healing Actions
        - 🟢 Healthy → No action
        - 🟡 Degraded → Scale/optimize
        - 🔴 Critical → Auto-restart
        
        **Safety**: 120s cooldown, max 3 restarts
        """)

# Footer
st.markdown("---")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Status**: 🟢 System Ready")
with col2:
    st.markdown(f"**Last Update**: {datetime.now().strftime('%H:%M:%S')}")
with col3:
    st.markdown("**Mode**: 🚀 Live Production")
