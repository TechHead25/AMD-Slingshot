# Global Deployment Runbook

This runbook is for rolling out smart-pest-edge-trap across multiple regions with Raspberry Pi VM edges.

## 1) Target Topology

- Regional cloud nodes: US, EU, APAC
- Each region runs:
  - FastAPI server (`cloud_server`)
  - PostgreSQL database
  - Dashboard endpoint
- Edge devices are assigned to nearest region using `server_url` in edge config.

## 2) Regional Server Requirements

- Python 3.10+
- Reverse proxy/load balancer in front of FastAPI
- TLS termination at proxy
- Postgres backup + retention policy
- Health checks:
  - `/health`
  - `/devices`
  - `/pest-stats`

## 3) Windows Region Quick Start

From project root:

```powershell
Set-Location "c:\Projects\AMD\Green Edge ai\smart-pest-edge-trap"
.
\deployment\windows\prepare_global_server.ps1 -Port 8000
```

Then start server:

```powershell
.
\deployment\windows\start_server.ps1 -Host 0.0.0.0 -Port 8000
```

## 4) Generate Edge Config For Raspberry Pi VM

From project root (Windows host):

```powershell
.
\deployment\windows\generate_edge_config.ps1 -DeviceId edge-pi-vm-001 -Location "Farm Block A" -OutputPath "edge_device_linux\config.generated.yaml"
```

Copy generated file to Pi VM and save as `edge_device_linux/config.yaml`.

## 5) Raspberry Pi VM Rollout

On each Pi VM:

```bash
cd smart-pest-edge-trap
bash deployment/raspi-vm/install_edge.sh /opt/smart-pest-edge-trap
cp edge_device_linux/config.generated.yaml edge_device_linux/config.yaml
sudo cp deployment/raspi-vm/edge_device.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now edge-device
```

## 6) Validation Checklist

- Server returns `{"status":"ok"}` on `/health`
- Device appears on `/devices` as `ONLINE`
- `/pest-stats` totals increase over time
- Stop server: edge switches OFFLINE and buffers telemetry
- Start server: buffer syncs and `synced_points` increases

## 7) Production Hardening Checklist

- Device auth token per edge
- TLS everywhere
- Centralized logs + alerts
- DB backups + disaster recovery drills
- OTA model/application rollout strategy
