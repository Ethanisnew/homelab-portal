"""Authentication API blueprint."""
from flask import Blueprint, request, jsonify, session, redirect, url_for
from werkzeug.security import check_password_hash

from app.models import get_user_by_username

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


def login_required(f):
    """Decorator to require login for API routes."""
    from functools import wraps

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)

    return decorated_function


@auth_bp.route("/login", methods=["POST"])
def login():
    """User login endpoint."""
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400

    user = get_user_by_username(username)

    if user and check_password_hash(user["password_hash"], password):
        session.permanent = True
        session["logged_in"] = True
        session["username"] = username
        return jsonify({"message": "Login successful"}), 200

    return jsonify({"error": "Invalid credentials"}), 401


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """User logout endpoint."""
    session.clear()
    return jsonify({"message": "Logged out"}), 200


@auth_bp.route("/check", methods=["GET"])
def check_auth():
    """Check if user is authenticated."""
    if session.get("logged_in"):
        return jsonify({"authenticated": True, "username": session.get("username")}), 200
    return jsonify({"authenticated": False}), 401