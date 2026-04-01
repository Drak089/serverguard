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
command -v python3 >/dev/null 2>&1 || error "python3 not found. Install it first: apt install python3 python3-venv"

# Ensure venv module is available (may be a separate package on Debian/Ubuntu)
python3 -m venv --help >/dev/null 2>&1 || {
    warn "python3-venv not found, installing..."
    apt-get install -y python3-venv 2>/dev/null || yum install -y python3-venv 2>/dev/null || true
}

# --- Install files ---
log "Installing agent to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR/collectors"

# Copy agent files (must run from agent directory)
if [[ -f "./agent.py" ]]; then
    cp -r ./* "$INSTALL_DIR/"
else
    error "Agent files not found. Please run this script from the agent directory."
fi

# Create venv and install dependencies inside it (avoids PEP 668 restriction)
log "Creating Python virtual environment..."
python3 -m venv "$INSTALL_DIR/venv"
"$INSTALL_DIR/venv/bin/pip" install -q -r "$INSTALL_DIR/requirements.txt"

# --- Write config ---
cat > "$INSTALL_DIR/.env" <<EOF
SERVERGUARD_BACKEND=$BACKEND_URL
SERVERGUARD_TOKEN=$TOKEN
SERVERGUARD_INTERVAL=$INTERVAL
EOF
chmod 600 "$INSTALL_DIR/.env"

# --- Create dedicated service user ---
if ! id -u serverguard >/dev/null 2>&1; then
    log "Creating 'serverguard' system user..."
    useradd --system --no-create-home --shell /usr/sbin/nologin serverguard
fi

# Add to docker group if it exists (needed to read Docker socket)
if getent group docker >/dev/null 2>&1; then
    log "Adding 'serverguard' user to 'docker' group..."
    usermod -aG docker serverguard
fi

chown -R serverguard:serverguard "$INSTALL_DIR"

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
ExecStart=$INSTALL_DIR/venv/bin/python $INSTALL_DIR/agent.py
Restart=always
RestartSec=15
User=serverguard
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
