#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   bash deployment/raspi-vm/install_edge.sh /opt/smart-pest-edge-trap

TARGET_DIR="${1:-/opt/smart-pest-edge-trap}"
PYTHON_BIN="python3"

echo "[1/6] Installing OS packages..."
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip rsync

echo "[2/6] Creating target dir: ${TARGET_DIR}"
sudo mkdir -p "${TARGET_DIR}"
sudo chown -R "$USER":"$USER" "${TARGET_DIR}"

echo "[3/6] Syncing project files..."
rsync -av --delete ./ "${TARGET_DIR}/"

echo "[4/6] Creating virtual environment..."
cd "${TARGET_DIR}"
${PYTHON_BIN} -m venv .venv
source .venv/bin/activate

echo "[5/6] Installing dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo "[6/6] Preparing runtime directories..."
mkdir -p edge_device_linux/storage edge_device_linux/model sample_insects

cat <<'EOF'

Install complete.

Next steps:
1) Edit edge config:
   cp edge_device_linux/config.raspi-vm.yaml.example edge_device_linux/config.yaml
   nano edge_device_linux/config.yaml

2) Start edge manually for smoke test:
   source .venv/bin/activate
   python -m edge_device_linux.main --config edge_device_linux/config.yaml --demo-images sample_insects

3) Optional: install as systemd service:
   sudo cp deployment/raspi-vm/edge_device.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now edge-device
   sudo systemctl status edge-device

EOF
