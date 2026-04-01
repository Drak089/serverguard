"""
Collects Docker container info. Gracefully skips if Docker is not available.
"""
import subprocess
import json


def get_containers() -> list:
    containers = []
    try:
        result = subprocess.run(
            [
                "docker", "ps", "-a",
                "--format",
                '{"id":"{{.ID}}","name":"{{.Names}}","image":"{{.Image}}",'
                '"status":"{{.Status}}","state":"{{.State}}","ports":"{{.Ports}}"}',
            ],
            capture_output=True, text=True, timeout=10
        )
        for line in result.stdout.strip().splitlines():
            if line:
                containers.append(json.loads(line))
    except (FileNotFoundError, subprocess.TimeoutExpired):
        # Docker not installed or not reachable — that's fine
        pass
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
