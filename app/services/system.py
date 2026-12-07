"""System monitoring and health services."""
import os
import socket
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

import psutil


@dataclass
class SystemStats:
    """System resource statistics."""
    cpu_percent: float
    ram_percent: float
    disk_percent: float


@dataclass
class ServiceStatus:
    """Service status information."""
    name: str
    port: int
    status: bool


@dataclass
class DiskInfo:
    """Disk usage information."""
    total_gb: float
    used_gb: float
    free_gb: float
    percent_used: float


@dataclass
class NetworkInfo:
    """Network I/O information."""
    sent_mb: float
    recv_mb: float


@dataclass
class PowerInfo:
    """Battery/power information."""
    percent: Optional[int]
    plugged_in: Optional[bool]
    time_left: Optional[int]  # minutes


@dataclass
class LoadInfo:
    """System load average."""
    load_1min: float
    load_5min: float
    load_15min: float


@dataclass
class HealthData:
    """Complete health check data."""
    services: Dict[str, ServiceStatus]
    power: PowerInfo
    disk: DiskInfo
    network: NetworkInfo
    uptime_hours: float
    load: LoadInfo


def check_port(port: int, host: str = "127.0.0.1", timeout: float = 0.3) -> bool:
    """Check if a TCP port is open."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False


def get_system_stats() -> SystemStats:
    """Get current system resource usage."""
    return SystemStats(
        cpu_percent=psutil.cpu_percent(interval=None),
        ram_percent=psutil.virtual_memory().percent,
        disk_percent=psutil.disk_usage("/").percent,
    )


def get_service_statuses() -> Dict[str, ServiceStatus]:
    """Check status of configured services."""
    services_config = [
        ("SSH Server", 22),
        ("PostgreSQL DB", 5432),
        ("Pi-hole DNS", 53),
        ("Pi-hole Web", 80),
        ("Filebrowser", 8081),
    ]

    services = {}
    for name, port in services_config:
        services[name] = ServiceStatus(name=name, port=port, status=check_port(port))

    # Always add the portal itself
    services["Homelab Portal"] = ServiceStatus(name="Homelab Portal", port=5000, status=True)

    return services


def get_power_info() -> PowerInfo:
    """Get battery/power information."""
    bat = psutil.sensors_battery()
    if bat is None:
        return PowerInfo(percent=None, plugged_in=None, time_left=None)

    time_left = None
    if bat.secsleft and bat.secsleft > 0 and bat.secsleft != psutil.POWER_TIME_UNLIMITED:
        time_left = round(bat.secsleft / 60)

    return PowerInfo(
        percent=round(bat.percent),
        plugged_in=bat.power_plugged,
        time_left=time_left,
    )


def get_disk_info() -> DiskInfo:
    """Get disk usage information."""
    disk = psutil.disk_usage("/")
    gb = 1024 ** 3
    return DiskInfo(
        total_gb=round(disk.total / gb, 1),
        used_gb=round(disk.used / gb, 1),
        free_gb=round(disk.free / gb, 1),
        percent_used=disk.percent,
    )


def get_network_info() -> NetworkInfo:
    """Get network I/O statistics."""
    net = psutil.net_io_counters()
    mb = 1024 ** 2
    return NetworkInfo(
        sent_mb=round(net.bytes_sent / mb, 1),
        recv_mb=round(net.bytes_recv / mb, 1),
    )


def get_load_info() -> LoadInfo:
    """Get system load averages."""
    try:
        load = os.getloadavg()
        return LoadInfo(
            load_1min=round(load[0], 2),
            load_5min=round(load[1], 2),
            load_15min=round(load[2], 2),
        )
    except (AttributeError, OSError):
        # Windows doesn't have getloadavg
        return LoadInfo(load_1min=0.0, load_5min=0.0, load_15min=0.0)


def get_uptime_hours() -> float:
    """Get system uptime in hours."""
    return round((time.time() - psutil.boot_time()) / 3600, 1)


def get_full_health_data() -> HealthData:
    """Get complete health check data."""
    return HealthData(
        services=get_service_statuses(),
        power=get_power_info(),
        disk=get_disk_info(),
        network=get_network_info(),
        uptime_hours=get_uptime_hours(),
        load=get_load_info(),
    )