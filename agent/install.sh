#!/bin/bash
# ServerGuard Agent – One-Line Installer
# Usage: curl -sSL https://your-domain.com/install.sh | bash -s -- --backend URL --token TOKEN

set -e

INSTALL_DIR="/opt/serverguard-agent"
SERVICE_NAME="serverguard-agent"
REPO_URL="https://github.com/YOUR_USERNAME/serverguard"  # TODO: update when repo is live

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()    { echo -e "${GREEN}[ServerGuard]${NC} $1"; }
warn()   { echo -e "${YELLOW}[WARN]${NC} $1"; }
error()  { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# --- Parse arguments ---
BACKEND_URL=""
TOKEN=""
INTERVAL=30

while [[ $# -gt 0 ]]; do
    case $1 in
        --backend) BACKEND_URL="$2"; shift 2 ;;
        --token)   TOKEN="$2";       shift 2 ;;
        --interval) INTERVAL="$2";  shift 2 ;;
        *) error "Unknown argument: $1" ;;
    esac
done

[[ -z "$BACKEND_URL" ]] && error "--backend URL is required"
[[ -z "$TOKEN" ]]       && error "--token TOKEN is required"

# --- Check root ---
[[ $EUID -ne 0 ]] && error "Please run as root (sudo bash install.sh ...)"

# --- Dependencies ---
log "Checking dependencies..."
command -v python3 >/dev/null 2>&1 || error "python3 not found. Install it first."
command -v pip3    >/dev/null 2>&1 || { warn "pip3 not found, installing..."; apt-get install -y python3-pip 2>/dev/null || yum install -y python3-pip 2>/dev/null; }

# --- Install files ---
log "Installing agent to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR/collectors"

# Download agent files (or copy if running locally)
if [[ -f "./agent.py" ]]; then
    cp -r ./* "$INSTALL_DIR/"
else
    error "Agent files not found. Please run this script from the agent directory."
fi

cd "$INSTALL_DIR"
pip3 install -q -r requirements.txt

# --- Write config ---
cat > "$INSTALL_DIR/.env" <<EOF
SERVERGUARD_BACKEND=$BACKEND_URL
SERVERGUARD_TOKEN=$TOKEN
SERVERGUARD_INTERVAL=$INTERVAL
EOF
chmod 600 "$INSTALL_DIR/.env"

# --- Systemd service ---
log "Creating systemd service..."
cat > "/etc/systemd/system/${SERVICE_NAME}.service" <<EOF
[Unit]
Description=ServerGuard Monitoring Agent
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=$INSTALL_DIR
EnvironmentFile=$INSTALL_DIR/.env
ExecStart=python3 $INSTALL_DIR/agent.py
Restart=always
RestartSec=15
User=nobody
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable "$SERVICE_NAME"
systemctl start  "$SERVICE_NAME"

log "Agent installed and started!"
log "Status: systemctl status $SERVICE_NAME"
log "Logs:   journalctl -u $SERVICE_NAME -f"
