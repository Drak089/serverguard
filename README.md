# ServerGuard

Self-hosted server monitoring, security auditing, and service dashboard for homelabs, NAS devices, and small servers.

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Docker](https://img.shields.io/badge/docker-compose-2496ED)

---

## What it does

ServerGuard consists of a lightweight agent that runs on each server and a central dashboard deployed via Docker Compose.

**Monitoring**
- CPU, memory, disk usage with live progress bars
- Historical CPU & memory charts (last 60 minutes)
- Network stats, uptime, core count
- Open ports with process names
- Docker container status (running / stopped)
- Systemd service overview
- Auto-refresh every 15 seconds

**Security Audit** — runs automatically on every agent report
- SSH config: PermitRootLogin, password authentication, default port
- Firewall status (ufw / firewalld / iptables)
- Users with UID 0 (besides root)
- Sudoers NOPASSWD entries
- Failed SSH login attempts (last 24h via journalctl or auth.log)
- Automatic security update configuration (unattended-upgrades / dnf-automatic)

**Alerting**
- Telegram notifications for: server offline / recovered, CPU/RAM/disk over threshold
- Per-server, per-type cooldown (no spam — configurable, default 60 min)
- Read-only partitions excluded from disk alerts
- Alert history in the dashboard

**Services**
- Auto-discover services from running Docker containers (reads port mappings)
- Icon and color mapping for 20+ common homelab apps
- Add, edit, and remove bookmarks manually
- Quick-open links to each service

---

## Architecture

```
┌─────────────────────┐        HTTP/Bearer        ┌──────────────────────────┐
│  Agent (systemd)    │  ──────────────────────►  │  Backend (FastAPI)       │
│  runs on each host  │                            │  SQLite · JWT auth       │
└─────────────────────┘                            └──────────┬───────────────┘
                                                              │
                                                   ┌──────────▼───────────────┐
                                                   │  Frontend (React + Nginx)│
                                                   │  dark dashboard · charts │
                                                   └──────────────────────────┘
```

The agent collects data using `psutil` and subprocess calls — no kernel modules, no root required for most checks. The backend and frontend run together via Docker Compose on any Linux machine or NAS.

---

## Quick start

### 1. Deploy the dashboard

```bash
git clone <repo-url>
cd serverguard

cp .env.example .env
# Edit .env — set a secret key and your admin password

docker compose up -d
```

Dashboard is available at `http://your-server-ip:3000`

### 2. Generate an agent token

Log in to the dashboard (`admin` / your password). If no servers are connected yet, the dashboard shows a token generator. Enter a label and click **Generate token**.

### 3. Install the agent on a server

Copy the `agent/` directory to the target machine and run:

```bash
sudo bash install.sh \
  --backend http://your-dashboard-ip:8000 \
  --token <generated-token>
```

The installer:
- Creates a Python virtual environment under `/opt/serverguard-agent/venv`
- Creates a `serverguard` system user (added to the `docker` group for container visibility)
- Registers a systemd service that starts on boot

Check agent status:
```bash
sudo systemctl status serverguard-agent
sudo journalctl -u serverguard-agent -f
```

---

## Configuration

### Dashboard (`.env`)

| Variable | Default | Description |
|---|---|---|
| `SERVERGUARD_SECRET` | — | **Required.** JWT signing secret. Generate with `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `SERVERGUARD_ADMIN_USER` | `admin` | Dashboard login username |
| `SERVERGUARD_ADMIN_PASS` | `changeme` | Dashboard login password — **change this** |
| `JWT_EXPIRE_MINUTES` | `480` | Session duration (8h default) |
| `TELEGRAM_BOT_TOKEN` | — | Telegram bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | — | Your Telegram chat ID |
| `ALERT_CPU_THRESHOLD` | `90` | CPU % threshold for alerts |
| `ALERT_MEM_THRESHOLD` | `90` | Memory % threshold for alerts |
| `ALERT_DISK_THRESHOLD` | `90` | Disk % threshold for alerts (read-only partitions excluded) |
| `ALERT_COOLDOWN_MINUTES` | `60` | Minutes between repeated alerts for the same issue |

### Agent (install flags)

| Flag | Env var | Default | Description |
|---|---|---|---|
| `--backend` | `SERVERGUARD_BACKEND` | `http://localhost:8000` | Backend URL |
| `--token` | `SERVERGUARD_TOKEN` | — | Agent token from dashboard |
| `--interval` | `SERVERGUARD_INTERVAL` | `30` | Seconds between reports |

### Telegram setup

1. Create a bot via [@BotFather](https://t.me/BotFather) → `/newbot`
2. Get your chat ID: send a message to your bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates`
3. Add both values to `.env` and restart: `docker compose up -d backend`
4. Test via the **Alerts** page → **Send test message**

---

## Server status thresholds

| Status | Condition |
|---|---|
| Online | Last report < 90 seconds ago |
| Warning | Last report 90s – 10 minutes ago |
| Offline | Last report > 10 minutes ago |

---

## Tech stack

| Layer | Technology |
|---|---|
| Agent | Python 3.11+, psutil, requests |
| Backend | FastAPI, SQLAlchemy, SQLite, python-jose, httpx |
| Frontend | React 18, Vite, Tailwind CSS, Recharts |
| Deployment | Docker Compose, Nginx |

---

## Tested on

- Ubuntu 22.04 / 24.04
- Debian 12
- Ugreen UGOS Pro (DXP4800)
- Runs inside Docker for local testing (limited security audit coverage)

---

## Roadmap

- [ ] Multi-user support
- [ ] CVE scanning (cross-reference installed packages)
- [ ] Prometheus metrics export
- [ ] Discord / Email alerting
- [ ] Mobile-friendly layout improvements

---

## License

MIT
