"""Configuration management for the Homelab Portal."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
NOTES_DIR = UPLOAD_DIR / "notes"
NOTES_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class Config:
    """Base configuration."""
    SECRET_KEY = os.getenv("SECRET_KEY", "***REMOVED***")
    PERMANENT_SESSION_LIFETIME = 1800  # 30 minutes
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB

    # Database
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_NAME = os.getenv("DB_NAME", "homelab_app")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASS = os.getenv("DB_PASS")

    # External APIs
    WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
    CITY = os.getenv("CITY", "replace-with-city")

    # Email (for daily briefing)
    BRIEFING_SENDER = os.getenv("BRIEFING_SENDER")
    BRIEFING_APP_PASSWORD = os.getenv("BRIEFING_APP_PASSWORD")
    BRIEFING_RECEIVER = os.getenv("BRIEFING_RECEIVER")
    BRIEFING_CITY = os.getenv("BRIEFING_CITY", "replace-with-city")

    # Server
    PORTAL_HOST = os.getenv("PORTAL_HOST", "0.0.0.0")
    PORTAL_PORT = int(os.getenv("PORTAL_PORT", "5000"))

    # News
    NEWS_FEED_URL = "https://jamaica-gleaner.com/feed/news.xml"
    NEWS_CACHE_SECONDS = 600

    # File paths
    UPLOAD_FOLDER = str(UPLOAD_DIR)
    NOTES_FOLDER = str(NOTES_DIR)

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = BASE_DIR / "app.log"


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    LOG_LEVEL = "DEBUG"


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    # In production, SECRET_KEY must be set via environment variable
    # DEBUG = False is default


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    DEBUG = True
    DB_NAME = "homelab_test"


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}