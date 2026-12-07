"""API package - registers all API blueprints."""
from flask import Blueprint

# Import all blueprints
from app.api.auth import auth_bp
from app.api.system import system_bp
from app.api.todos import todos_bp
from app.api.notes import notes_bp
from app.api.news import news_bp
from app.api.quotes import quotes_bp
from app.api.files import files_bp

# Main API blueprint
api_bp = Blueprint("api", __name__)

# Register sub-blueprints
api_bp.register_blueprint(auth_bp)
api_bp.register_blueprint(system_bp)
api_bp.register_blueprint(todos_bp)
api_bp.register_blueprint(notes_bp)
api_bp.register_blueprint(news_bp)
api_bp.register_blueprint(quotes_bp)
api_bp.register_blueprint(files_bp)

__all__ = ["api_bp"]