#!/usr/bin/env bash
# setup.sh - prepare randomProject on Raspberry Pi OS (Bookworm).
# Safe to run more than once.
#
#   ./setup.sh             install dependencies and create the venv
#   ./setup.sh --service   ...and also install + start the systemd service
#   ./setup.sh --remove-service   stop, disable and delete the systemd service
#                                 (the venv, code and logs are left in place)
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as your normal user (it calls sudo where needed), not as root." >&2
  exit 1
fi

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/venv"
RUN_USER="$(id -un)"

# System packages the project needs (the venv reads these via
# --system-site-packages, which avoids slow compiles on a Pi 1).
APT_PACKAGES="python3-venv python3-gpiozero python3-lgpio"

INSTALL_SERVICE=false
REMOVE_SERVICE=false
case "${1:-}" in
  "")               ;;
  --service)        INSTALL_SERVICE=true ;;
  --remove-service) REMOVE_SERVICE=true ;;
  *) echo "Usage: $0 [--service | --remove-service]" >&2; exit 1 ;;
esac

# Removal does its job and exits before any install steps run.
if [ "$REMOVE_SERVICE" = true ]; then
  echo "==> Removing the systemd service"
  sudo systemctl disable --now randomProject.service 2>/dev/null || true
  sudo rm -f /etc/systemd/system/randomProject.service
  sudo systemctl daemon-reload
  echo "Service removed. The venv, code and clicks.log were left untouched."
  exit 0
fi

echo "==> Installing system packages: $APT_PACKAGES"
sudo apt-get update
sudo apt-get install -y $APT_PACKAGES

echo "==> Creating the virtual environment"
if [ -x "$VENV_DIR/bin/python" ]; then
  echo "    venv already exists, keeping it"
else
  python3 -m venv --system-site-packages "$VENV_DIR"
fi

if [ -s "$PROJECT_DIR/requirements.txt" ]; then
  echo "==> Installing pip requirements"
  "$VENV_DIR/bin/pip" install -r "$PROJECT_DIR/requirements.txt"
fi

echo "==> Checking that the venv can import gpiozero and lgpio"
"$VENV_DIR/bin/python" -c "import gpiozero, lgpio; print('    OK, gpiozero', gpiozero.__version__)"

if [ "$INSTALL_SERVICE" = true ]; then
  echo "==> Installing the systemd service (user: $RUN_USER, dir: $PROJECT_DIR)"
  sudo tee /etc/systemd/system/randomProject.service >/dev/null <<EOF
[Unit]
Description=randomProject does not so random stuff
After=multi-user.target

[Service]
User=$RUN_USER
WorkingDirectory=$PROJECT_DIR
ExecStart=$VENV_DIR/bin/python $PROJECT_DIR/click_logger.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
  sudo systemctl daemon-reload
  sudo systemctl enable --now randomProject.service
  systemctl --no-pager status randomProject.service || true
fi

echo "Done."