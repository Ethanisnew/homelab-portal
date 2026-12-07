"""System monitoring API blueprint."""
from flask import Blueprint, jsonify

from app.services import (
    get_system_stats,
    get_full_health_data,
    weather_service,
    WeatherData,
)

system_bp = Blueprint("system", __name__, url_prefix="/api")


@system_bp.route("/stats")
def stats():
    """Get system resource statistics."""
    data = get_system_stats()
    return jsonify(
        cpu_percent=data.cpu_percent,
        ram_percent=data.ram_percent,
        disk_percent=data.disk_percent,
    )


@system_bp.route("/security")
def security():
    """Get full health check data."""
    health = get_full_health_data()

    # Convert dataclasses to dict for JSON serialization
    services = {
        name: {"port": s.port, "status": s.status}
        for name, s in health.services.items()
    }

    power = health.power
    power_data = {
        "percent": power.percent,
        "plugged_in": power.plugged_in,
        "time_left": power.time_left,
    }

    disk = health.disk
    disk_data = {
        "total_gb": disk.total_gb,
        "used_gb": disk.used_gb,
        "free_gb": disk.free_gb,
        "percent_used": disk.percent_used,
    }

    network = health.network
    network_data = {
        "sent_mb": network.sent_mb,
        "recv_mb": network.recv_mb,
    }

    load = health.load
    load_data = {
        "1min": load.load_1min,
        "5min": load.load_5min,
        "15min": load.load_15min,
    }

    return jsonify(
        services=services,
        power=power_data,
        disk=disk_data,
        network=network_data,
        uptime_hours=health.uptime_hours,
        load=load_data,
    )


@system_bp.route("/weather")
def weather():
    """Get current weather data."""
    weather_data: WeatherData = weather_service.get_weather()

    if weather_data is None:
        return jsonify({"error": "Weather unavailable"}), 502

    return jsonify(
        city=weather_data.city,
        temp=weather_data.temp,
        feels_like=weather_data.feels_like,
        description=weather_data.description,
        humidity=weather_data.humidity,
        wind_speed=weather_data.wind_speed,
    )