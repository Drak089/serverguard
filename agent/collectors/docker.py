"""
Collects Docker container info. Gracefully skips if Docker is not available.
"""
import subprocess
import json


def get_containers() -> list:
    containers = []

    # Try `--format json` first (Docker 20.10+, outputs one JSON object per line)
    for fmt_arg in ['json', '{{json .}}']:
        try:
            result = subprocess.run(
                ["docker", "ps", "-a", "--format", fmt_arg],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode != 0:
                continue
            parsed = []
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            if parsed:
                # Normalize field names (Docker uses Title case with `json` format)
                containers = [
                    {
                        "id":     c.get("ID") or c.get("id", ""),
                        "name":   c.get("Names") or c.get("name", ""),
                        "image":  c.get("Image") or c.get("image", ""),
                        "status": c.get("Status") or c.get("status", ""),
                        "state":  (c.get("State") or c.get("state", "")).lower(),
                        "ports":  c.get("Ports") or c.get("ports", ""),
                    }
                    for c in parsed
                ]
                return containers
            # If result was empty (no containers), still treat as success
            if result.returncode == 0 and not result.stderr:
                return []
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return []

    return containers


def collect() -> dict:
    containers = get_containers()
    return {
        "available": len(containers) > 0 or _docker_installed(),
        "containers": containers,
        "running": sum(1 for c in containers if c.get("state") == "running"),
        "stopped": sum(1 for c in containers if c.get("state") != "running"),
    }


def _docker_installed() -> bool:
    try:
        subprocess.run(["docker", "--version"], capture_output=True, timeout=5)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
