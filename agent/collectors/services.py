"""
Collects running systemd services and open ports from the host system.
"""
import subprocess
import psutil


def get_systemd_services() -> list:
    services = []
    try:
        result = subprocess.run(
            ["systemctl", "list-units", "--type=service", "--no-pager", "--no-legend"],
            capture_output=True, text=True, timeout=10
        )
        for line in result.stdout.strip().splitlines():
            parts = line.split(None, 4)
            if len(parts) >= 4:
                services.append({
                    "name": parts[0].removesuffix(".service"),
                    "load": parts[1],
                    "active": parts[2],
                    "sub": parts[3],
                    "description": parts[4] if len(parts) > 4 else "",
                })
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return services


def get_open_ports() -> list:
    ports = []
    seen = set()
    for conn in psutil.net_connections(kind="inet"):
        if conn.status == "LISTEN" and conn.laddr:
            port = conn.laddr.port
            if port not in seen:
                seen.add(port)
                try:
                    proc = psutil.Process(conn.pid) if conn.pid else None
                    proc_name = proc.name() if proc else "unknown"
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    proc_name = "unknown"
                ports.append({
                    "port": port,
                    "address": conn.laddr.ip,
                    "process": proc_name,
                    "pid": conn.pid,
                })
    return sorted(ports, key=lambda x: x["port"])


def collect() -> dict:
    return {
        "systemd_services": get_systemd_services(),
        "open_ports": get_open_ports(),
    }
