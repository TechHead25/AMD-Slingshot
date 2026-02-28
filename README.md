# smart-pest-edge-trap

Production-style, modular edge-AI pest detection system with resilient OFFLINE fallback mode.

## Architecture

- **Edge device (Linux VM / Raspberry Pi simulation):**
  - Captures image from webcam or demo folder
  - Runs TFLite inference
  - Maintains pest counts
  - Sends telemetry + heartbeat to cloud
  - Switches ONLINE/OFFLINE automatically
  - Buffers unsent telemetry locally (SQLite)
  - Syncs buffered telemetry when cloud returns

- **Cloud server (Windows main system compatible):**
  - FastAPI backend
  - Telemetry + heartbeat APIs
  - Device status tracking (ONLINE/OFFLINE/LAST SEEN)
  - Alert threshold logic
  - Dashboard (Chart.js)
  - SQLite by default, PostgreSQL via Docker Compose

- **AI training:**
  - MobileNetV2 classifier training
  - Dataset loader + augmentation
  - TFLite export (optimized int8 conversion pipeline)

## Project Structure

```
smart-pest-edge-trap/
├── edge_device_linux/
│   ├── capture/
│   │   └── camera.py
│   ├── infer/
│   │   ├── pest_labels.txt
│   │   └── tflite_infer.py
│   ├── device/
│   │   ├── connectivity.py
│   │   ├── fallback_storage.py
│   │   ├── heartbeat.py
│   │   ├── local_display.py
│   │   ├── pest_counter.py
│   │   └── scheduler.py
│   ├── comms/
│   │   └── api_client.py
│   ├── config.yaml
│   └── main.py
├── cloud_server/
│   ├── app/
│   │   ├── alerts.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── routes.py
│   ├── dashboard/
│   │   ├── charts.js
│   │   ├── index.html
│   │   └── style.css
│   └── requirements.txt
├── ai_training/
│   ├── config.yaml
│   ├── dataset_loader.py
│   ├── export_tflite.py
│   └── train.py
├── shared/
│   └── schema.py
├── docker/
│   ├── edge.Dockerfile
│   └── server.Dockerfile
├── sample_insects/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Edge Config

Edit `edge_device_linux/config.yaml`:

```yaml
device_id: "edge-pi-001"
location: "Farm Block A"
server_url: "http://127.0.0.1:8000"
capture_interval_sec: 5
retry_interval_sec: 8
model_path: "edge_device_linux/model/model.tflite"
labels_path: "edge_device_linux/infer/pest_labels.txt"
local_storage_path: "edge_device_linux/storage/fallback.db"
local_log_path: "edge_device_linux/storage/local_detections.jsonl"
heartbeat_interval_sec: 15
model_input_width: 224
model_input_height: 224
reset_interval_sec: 300
request_timeout_sec: 5
```

## Local Run (Without Docker)

### 1) Install dependencies

```bash
pip install -r requirements.txt
```

### 2) Start cloud server

```bash
uvicorn cloud_server.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Dashboard:

- http://127.0.0.1:8000/dashboard

### 3) Start edge device in demo image mode

```bash
python -m edge_device_linux.main --config edge_device_linux/config.yaml --demo-images ./sample_insects
```

## Docker Compose Run

```bash
docker compose up --build
```

Services:

- `db` (PostgreSQL)
- `server` (FastAPI on `:8000`)
- `edge` (Linux edge simulator)

## Edge Offline Fallback Demo (Hackathon Flow)

1. Start server + edge.
2. Observe edge console mode: `ONLINE` and telemetry arriving in dashboard.
3. Stop server (`CTRL+C` or stop container).
4. Observe edge switches to `OFFLINE` and keeps detecting pests.
5. Edge stores records into local SQLite buffer at `edge_device_linux/storage/fallback.db`.
6. Restart server.
7. Edge detects reconnection, sync worker flushes unsynced buffered data.
8. Dashboard updates with synced telemetry (`source = synced`).

## API Endpoints

- `POST /telemetry`
- `POST /heartbeat`
- `GET /devices`
- `GET /pest-stats`
- `GET /alerts`
- `GET /health`

### Telemetry Payload

```json
{
  "timestamp": "2026-02-26T12:30:00Z",
  "device_id": "edge-pi-001",
  "location": "Farm Block A",
  "pest_counts": {"armyworm": 5, "aphid": 2},
  "source": "realtime"
}
```

`source` may be:

- `realtime` (sent while online)
- `synced` (buffered offline, sent after reconnect)

## AI Training

1. Put dataset in folder format:

```
ai_training/dataset/
  aphid/
  armyworm/
  beetle/
  cutworm/
  locust/
```

2. Train:

```bash
python -m ai_training.train --config ai_training/config.yaml
```

3. Export TFLite:

```bash
python -m ai_training.export_tflite --config ai_training/config.yaml
```

4. Copy model for edge inference:

```bash
cp ai_training/output/model.tflite edge_device_linux/model/model.tflite
cp ai_training/output/pest_labels.txt edge_device_linux/infer/pest_labels.txt
```

## Logging and Resilience

- Edge logs ONLINE/OFFLINE transitions.
- Edge writes local detection stream to `edge_device_linux/storage/local_detections.jsonl`.
- Edge continues inference when server unavailable.
- Telemetry buffer is thread-safe via synchronized SQLite access.

## Deployment (Windows Host + Raspberry Pi VM Edge)

### A) Deploy Cloud Server on Windows Host (Main System)

1. Open PowerShell in project root and install server dependencies into venv:

```powershell
Set-Location "c:\Projects\AMD\Green Edge ai\smart-pest-edge-trap"
& "c:\Projects\AMD\Green Edge ai\.venv\Scripts\python.exe" -m pip install -r cloud_server/requirements.txt
```

2. Start server:

```powershell
Set-Location "c:\Projects\AMD\Green Edge ai\smart-pest-edge-trap"
& "c:\Projects\AMD\Green Edge ai\.venv\Scripts\python.exe" -m uvicorn cloud_server.app.main:app --host 0.0.0.0 --port 8000
```

3. Open inbound firewall port (once):

```powershell
New-NetFirewallRule -DisplayName "SmartPest-8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
```

4. Verify from host:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
```

### B) Deploy Edge Runtime on Raspberry Pi VM (Linux)

1. Copy this repo to Pi VM (or clone git), then run installer:

```bash
cd smart-pest-edge-trap
bash deployment/raspi-vm/install_edge.sh /opt/smart-pest-edge-trap
```

2. Configure edge to point to Windows host IP:

```bash
cd /opt/smart-pest-edge-trap
cp edge_device_linux/config.raspi-vm.yaml.example edge_device_linux/config.yaml
nano edge_device_linux/config.yaml
```

Set `server_url` to your Windows host LAN IP, for example:

```yaml
server_url: "http://192.168.1.50:8000"
```

3. Smoke-test edge manually:

```bash
cd /opt/smart-pest-edge-trap
source .venv/bin/activate
python -m edge_device_linux.main --config edge_device_linux/config.yaml --demo-images sample_insects
```

4. Run edge as service (auto-start on boot):

```bash
sudo cp deployment/raspi-vm/edge_device.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now edge-device
sudo systemctl status edge-device
```

### C) Validate End-to-End Connectivity

From Windows host:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/devices" | ConvertTo-Json -Depth 6
Invoke-RestMethod -Uri "http://127.0.0.1:8000/pest-stats" | ConvertTo-Json -Depth 6
Invoke-RestMethod -Uri "http://127.0.0.1:8000/alerts" | ConvertTo-Json -Depth 6
```

Device status should show `ONLINE` and telemetry should increase over time.

### D) Demo Resilience in Front of Evaluators

1. Keep edge running on Pi VM.
2. Stop cloud server on Windows host.
3. Show edge keeps detecting and buffering locally.
4. Restart cloud server.
5. Show `/pest-stats` `synced_points` increases and edge returns to `ONLINE`.

## Deploy Backend on Render

This repo includes a Render Blueprint file: `render.yaml`.

### 1) Push latest code to GitHub

```bash
git add .
git commit -m "Prepare Render deployment"
git push origin main
```

### 2) Create service in Render

1. Open Render dashboard.
2. Click **New +** → **Blueprint**.
3. Connect your GitHub repo.
4. Select branch `main`.
5. Render reads `render.yaml` and creates:
  - Web service: `smart-pest-edge-trap-server`
  - Managed Postgres: `smart-pest-edge-trap-db`

If deploying manually (without Blueprint), set runtime version explicitly:

- Environment variable: `PYTHON_VERSION=3.11.9`
- This repo also includes `.python-version` with `3.11.9`

### 3) Wait for deploy to finish

- Build command: `pip install -r cloud_server/requirements.txt`
- Start command: `uvicorn cloud_server.app.main:app --host 0.0.0.0 --port $PORT`

### 4) Validate

Use your Render URL (example):

```bash
https://smart-pest-edge-trap-server.onrender.com/health
https://smart-pest-edge-trap-server.onrender.com/dashboard
```

### 5) Point edge devices to Render

In edge config (`edge_device_linux/config.yaml`):

```yaml
server_url: "https://smart-pest-edge-trap-server.onrender.com"
```

### Notes

- Free tier may sleep after inactivity (cold starts).
- Keep `https://` in edge `server_url` for Render.
- Render DB URLs are automatically normalized in backend code.
- If you see `pydantic-core` metadata/build errors with Rust/maturin, your service is likely using Python 3.14. Set `PYTHON_VERSION=3.11.9` and redeploy with **Clear build cache**.
