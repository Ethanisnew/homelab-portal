"""Main entry point for the Homelab Portal application."""
import os

from app import create_app

# Create the Flask application
app = create_app()

if __name__ == "__main__":
    # Get configuration from environment
    host = os.getenv("PORTAL_HOST", "0.0.0.0")
    port = int(os.getenv("PORTAL_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    app.run(host=host, port=port, debug=debug)