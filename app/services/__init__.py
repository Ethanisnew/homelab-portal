"""Services package for business logic."""
from app.services.system import (
    SystemStats,
    ServiceStatus,
    DiskInfo,
    NetworkInfo,
    PowerInfo,
    LoadInfo,
    HealthData,
    get_system_stats,
    get_service_statuses,
    get_power_info,
    get_disk_info,
    get_network_info,
    get_load_info,
    get_uptime_hours,
    get_full_health_data,
)
from app.services.weather import WeatherData, WeatherService, weather_service
from app.services.notes import NoteData, NotesService, notes_service
from app.services.news import NewsArticle, NewsData, NewsService, news_service
from app.services.quotes import QuoteData, QuotesService, quotes_service

__all__ = [
    # System
    "SystemStats",
    "ServiceStatus",
    "DiskInfo",
    "NetworkInfo",
    "PowerInfo",
    "LoadInfo",
    "HealthData",
    "get_system_stats",
    "get_service_statuses",
    "get_power_info",
    "get_disk_info",
    "get_network_info",
    "get_load_info",
    "get_uptime_hours",
    "get_full_health_data",
    # Weather
    "WeatherData",
    "WeatherService",
    "weather_service",
    # Notes
    "NoteData",
    "NotesService",
    "notes_service",
    # News
    "NewsArticle",
    "NewsData",
    "NewsService",
    "news_service",
    # Quotes
    "QuoteData",
    "QuotesService",
    "quotes_service",
]