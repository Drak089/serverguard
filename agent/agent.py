"""
ServerGuard Agent
Collects system metrics and sends them to the ServerGuard backend.

Usage:
    python agent.py --backend http://your-server:8000 --token YOUR_TOKEN
"""
import argparse
import hashlib
import json
import logging
import os
import platform
import socket
import time

import requests

from collectors import system, services, docker, security

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("serverguard-agent")

DEFAULT_INTERVAL = 30  # seconds between data pushes


def get_host_id() -> str:
    """Stable unique ID derived from hostname + machine-id."""
    try:
        with open("/etc/machine-id") as f:
            machine_id = f.read().strip()
    except FileNotFoundError:
        machine_id = socket.gethostname()
    raw = f"{socket.gethostname()}-{machine_id}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def build_payload() -> dict:
    return {
        "host_id": get_host_id(),
        "hostname": socket.gethostname(),
        "os": platform.system(),
        "os_version": platform.version(),
        "arch": platform.machine(),
        "timestamp": time.time(),
        "system": system.collect(),
        "services": services.collect(),
        "docker": docker.collect(),
        "security": security.collect(),
    }


def send_payload(backend_url: str, token: str, payload: dict) -> bool:
    url = f"{backend_url.rstrip('/')}/api/v1/agents/report"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        resp.raise_for_status()
        log.info("Data sent successfully (HTTP %s)", resp.status_code)
        return True
    except requests.exceptions.ConnectionError:
        log.warning("Backend not reachable – will retry next interval")
    except requests.exceptions.Timeout:
        log.warning("Request timed out – will retry next interval")
    except requests.exceptions.HTTPError as e:
        log.error("Backend returned error: %s", e)
    return False


def run(backend_url: str, token: str, interval: int) -> None:
    log.info("ServerGuard Agent starting (host_id=%s)", get_host_id())
    log.info("Backend: %s | Interval: %ss", backend_url, interval)

    while True:
        try:
            payload = build_payload()
            send_payload(backend_url, token, payload)
        except Exception as e:
            log.error("Unexpected error during collection: %s", e)
        time.sleep(interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="ServerGuard Agent")
    parser.add_argument(
        "--backend",
        default=os.environ.get("SERVERGUARD_BACKEND", "http://localhost:8000"),
        help="Backend URL (or set SERVERGUARD_BACKEND env var)",
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("SERVERGUARD_TOKEN", ""),
        help="Agent token (or set SERVERGUARD_TOKEN env var)",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=int(os.environ.get("SERVERGUARD_INTERVAL", DEFAULT_INTERVAL)),
        help=f"Seconds between reports (default: {DEFAULT_INTERVAL})",
    )
    args = parser.parse_args()

    if not args.token:
        parser.error("--token is required (or set SERVERGUARD_TOKEN)")

    run(args.backend, args.token, args.interval)


if __name__ == "__main__":
    main()
