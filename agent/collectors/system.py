"""
Collects CPU, RAM, Disk, and Network metrics from the host system.
"""
import psutil
import time


def get_cpu() -> dict:
    return {
        "percent": psutil.cpu_percent(interval=1),
        "count_logical": psutil.cpu_count(logical=True),
        "count_physical": psutil.cpu_count(logical=False),
        "load_avg": list(psutil.getloadavg()),
    }


def get_memory() -> dict:
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "total": mem.total,
        "available": mem.available,
        "used": mem.used,
        "percent": mem.percent,
        "swap_total": swap.total,
        "swap_used": swap.used,
        "swap_percent": swap.percent,
    }


def get_disks() -> list:
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent,
                "readonly": "ro" in part.opts.split(","),
            })
        except PermissionError:
            continue
    return disks


def get_network() -> dict:
    counters = psutil.net_io_counters()
    interfaces = {}
    for iface, stats in psutil.net_if_stats().items():
        interfaces[iface] = {
            "is_up": stats.isup,
            "speed": stats.speed,
        }
    return {
        "bytes_sent": counters.bytes_sent,
        "bytes_recv": counters.bytes_recv,
        "packets_sent": counters.packets_sent,
        "packets_recv": counters.packets_recv,
        "interfaces": interfaces,
    }


def get_uptime() -> dict:
    boot_time = psutil.boot_time()
    uptime_seconds = int(time.time() - boot_time)
    return {
        "boot_time": boot_time,
        "uptime_seconds": uptime_seconds,
    }


def collect() -> dict:
    return {
        "cpu": get_cpu(),
        "memory": get_memory(),
        "disks": get_disks(),
        "network": get_network(),
        "uptime": get_uptime(),
    }
