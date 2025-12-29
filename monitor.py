import streamlit as st
import psutil
import time
import pandas as pd
import sqlite3
import plotly.express as px
import platform
import subprocess
from datetime import datetime
import random

# --- CONFIGURATION ---
st.set_page_config(
    page_title="NetGuard Enterprise",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('netguard.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS logs 
                 (timestamp TEXT, event_type TEXT, message TEXT)''')
    conn.commit()
    conn.close()

def log_event_to_db(event_type, message):
    conn = sqlite3.connect('netguard.db')
    c = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO logs VALUES (?, ?, ?)", (timestamp, event_type, message))
    conn.commit()
    conn.close()

def load_logs_from_db():
    conn = sqlite3.connect('netguard.db')
    df = pd.read_sql_query("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 50", conn)
    conn.close()
    return df

init_db()

# --- STYLING (CSS for Professional Look) ---
st.markdown("""
<style>
    /* Remove default top padding */
    .block-container { padding-top: 1rem; }
    
    /* Card Styling */
    .metric-card {
        background-color: #1E1E1E;
        border: 1px solid #333;
        border-radius: 4px;
        padding: 15px;
    }
</style>
""", unsafe_allow_html=True)

# --- FUNCTIONS ---
def get_network_latency(host="8.8.8.8"):
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    try:
        output = subprocess.check_output(["ping", param, "1", host], stderr=subprocess.STDOUT, universal_newlines=True)
        if "time=" in output: return float(output.split("time=")[1].split(" ")[0])
        elif "time" in output:
            part = [x for x in output.split() if "time" in x][0]
            return float(part.replace("time=", "").replace("ms", "").replace("<", ""))
        return 0.0
    except:
        return None

def simulate_system_error():
    errors = ["Packet Loss > 15%", "High CPU Load", "DNS Resolution Failed", "Unauthorized Access Attempt"]
    if random.random() > 0.95: 
        error = random.choice(errors)
        log_event_to_db("CRITICAL", error)
        return error
    return None

# --- HEADER ---
# Using Material Icons (Requires Streamlit 1.34+)
st.markdown("## :material/admin_panel_settings: NetGuard Enterprise Monitor")
st.markdown("**:material/router: System Status:** `ONLINE` | **:material/database: Database:** `CONNECTED`")
st.divider()

# --- METRICS ROW ---
if 'latency_history' not in st.session_state: st.session_state.latency_history = []

col1, col2, col3 = st.columns(3)
chart_placeholder = st.empty()
log_placeholder = st.empty()

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.markdown("### :material/settings: Control Panel")
    
    # Download Button with Icon
    df_logs = load_logs_from_db()
    if not df_logs.empty:
        csv = df_logs.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Export Audit Logs",
            data=csv,
            file_name="netguard_audit.csv",
            mime="text/csv",
            icon=":material/download:",  # Real Icon
            use_container_width=True
        )

    # Clear DB Button
    if st.button("Clear Event History", icon=":material/delete:", use_container_width=True):
        conn = sqlite3.connect('netguard.db')
        conn.cursor().execute("DELETE FROM logs")
        conn.commit()
        conn.close()
        st.rerun()

    st.divider()
    st.caption("NetGuard v1.0.4 | Build 2025")

# --- MAIN LOOP ---
while True:
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    latency = get_network_latency()

    # Metrics
    with col1: 
        st.metric("CPU Load", f"{cpu}%", border=True)
    with col2: 
        st.metric("Memory Usage", f"{ram}%", border=True)
    with col3: 
        if latency is not None: 
            st.metric("Network Latency", f"{latency}ms", border=True)
        else: 
            st.metric("Network Latency", "OFFLINE", border=True)

    # Charts
    current_time = datetime.now().strftime("%H:%M:%S")
    if latency is not None:
        st.session_state.latency_history.append({"Time": current_time, "Latency": latency})
    if len(st.session_state.latency_history) > 60: st.session_state.latency_history.pop(0)

    df_chart = pd.DataFrame(st.session_state.latency_history)
    if not df_chart.empty:
        # Minimalist "Bloomberg Terminal" style chart
        fig = px.area(df_chart, x="Time", y="Latency", template="plotly_dark")
        fig.update_traces(line_color='#00CC96', fill='tozeroy') # Professional Green
        fig.update_layout(
            height=350, 
            margin=dict(l=10, r=10, t=30, b=10),
            xaxis_title=None,
            yaxis_title="Latency (ms)",
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        chart_placeholder.plotly_chart(fig, use_container_width=True)

    # Alerts
    new_error = simulate_system_error()
    if new_error:
        # Professional Toast Notification
        st.toast(f"Alert: {new_error}", icon=":material/warning:")

    # Logs Table
    with log_placeholder.container():
        st.markdown("### :material/history: Event Log")
        df_display = load_logs_from_db()
        st.dataframe(
            df_display, 
            use_container_width=True, 
            hide_index=True,
            column_config={
                "timestamp": st.column_config.TextColumn("Timestamp", width="medium"),
                "event_type": st.column_config.TextColumn("Type", width="small"),
                "message": st.column_config.TextColumn("Message", width="large"),
            }
        )

    time.sleep(1)
    st.rerun()