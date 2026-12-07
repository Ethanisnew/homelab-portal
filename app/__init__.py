"""Flask application factory."""
import logging
from logging.handlers import RotatingFileHandler
import os
from flask import Flask

from app.config import config
from app.models import init_db
from app.api import api_bp
from app.views import views_bp


def create_app(config_name: str = None) -> Flask:
    """Create and configure the Flask application."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "default")

    app = Flask(__name__, 
                template_folder="app/templates",
                static_folder="app/static")
    
    # Load configuration
    app.config.from_object(config[config_name])

    # Set up database config for models
    app.config["DB_CONFIG"] = {
        "host": config[config_name].DB_HOST,
        "database": config[config_name].DB_NAME,
        "user": config[config_name].DB_USER,
        "password": config[config_name].DB_PASS,
    }

    # Configure logging
    configure_logging(app)

    # Initialize database
    with app.app_context():
        try:
            init_db()
            app.logger.info("Database initialized successfully")
        except Exception as e:
            app.logger.error(f"Database initialization failed: {e}")

    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(views_bp)

    # Error handlers
    register_error_handlers(app)

    # Jinja2 globals and filters
    register_template_globals(app)

    app.logger.info(f"Application started in {config_name} mode")
    return app


def configure_logging(app: Flask):
    """Configure application logging."""
    log_level = getattr(logging, app.config.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
    app.logger.setLevel(log_level)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_format = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    console_handler.setFormatter(console_format)
    app.logger.addHandler(console_handler)

    # File handler
    log_file = app.config.get("LOG_FILE")
    if log_file:
        file_handler = RotatingFileHandler(
            log_file, maxBytes=10 * 1024 * 1024, backupCount=5
        )
        file_handler.setLevel(log_level)
        file_format = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(message)s"
        )
        file_handler.setFormatter(file_format)
        app.logger.addHandler(file_handler)


def register_error_handlers(app: Flask):
    """Register error handlers."""

    @app.errorhandler(404)
    def not_found_error(error):
        return {"error": "Not found"}, 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"Internal server error: {error}")
        return {"error": "Internal server error"}, 500

    @app.errorhandler(Exception)
    def handle_exception(error):
        app.logger.exception(f"Unhandled exception: {error}")
        return {"error": "An unexpected error occurred"}, 500


def register_template_globals(app: Flask):
    """Register template globals and filters."""

    @app.template_global()
    def current_year():
        from datetime import datetime
        return datetime.now().year

    @app.template_filter("datetime_format")
    def datetime_format(value, format="%b %d, %Y %I:%M %p"):
        if value is None:
            return ""
        if isinstance(value, str):
            from datetime import datetime
            try:
                value = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return value
        return value.strftime(format)

    @app.template_filter("time_ago")
    def time_ago(value):
        if value is None:
            return ""
        from datetime import datetime, timezone
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return value
        now = datetime.now(timezone.utc)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        diff = now - value
        seconds = diff.total_seconds()
        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f"{minutes}m ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours}h ago"
        else:
            days = int(seconds / 86400)
            return f"{days}d ago"