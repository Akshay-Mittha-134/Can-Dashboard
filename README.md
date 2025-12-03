# CAN Bus — ECU Simulator & Web Dashboard

**CAN Bus ECU Simulator + Web Dashboard**

A lightweight, demo-ready CAN bus simulator that decodes DBC messages, forwards them over WebSocket, and drives a realtime browser dashboard for telemetry visualization. Built for interview/hackathon demos.

**Status:** ✅ Can Bus - Dashboard (CAN simulator + WebSocket forwarder + simple dashboard) — Completed


## Project summary

This project simulates an ECU sending CAN frames (DBC encoded), decodes messages using `cantools`, forwards decoded frames to a WebSocket server, and serves a browser dashboard (Chart.js) which visualizes signals in real-time (speed, RPM, engine temp, DTCs, etc.).

**Key features**
- DBC-based CAN message encoding/decoding (cantools)
- `python-can` usage for realistic message construction (virtual bus)
- Deterministic scheduler for generating periodic signals
- WebSocket forwarder to broadcast decoded frames to browser dashboards
- Modern dashboard (Chart.js) with controls and event list
- Designed for interviews and demos; no hardware required


## Repo structure (can-dashboard)

```text
can-dashboard
├─ run_all.py              # Main runner (scheduler + forwarder + web ws)
├─ can_publisher.py        # Builds CAN frames from DBC and publishes to bus
├─ bus_forwarder.py        # Reads messages (or queue) and forwards to WS clients
├─ model.py                # Simple vehicle model & PID (if present)
├─ vehicle.dbc             # DBC file (example)
├─ index.html              # Dashboard UI (Chart.js, WebSocket client)
├─ demo_screenshots.docx   # Screenshots of Dashboard 
├─ scheduler.py            # Scheduling Functions
├─ main_scheduler.py       # Main Scheduler 
├─ requirements.txt        # Requirements to Run 
├─ README.md
└─ LICENSE
```

1. Create & activate virtual environment:

python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

2. Install dependencies:

pip install --upgrade pip
pip install -r requirements.txt

3. Run the simulator:

python run_all.py

4. Serve the dashboard(if using static files):

# from the web/ folder
python -m http.server 8000
# open http://127.0.0.1:8000 in your browser
