"""View blueprints for page routes."""
from flask import Blueprint, render_template, session, redirect, url_for
from functools import wraps

views_bp = Blueprint("views", __name__)


def login_required(f):
    """Decorator to require login for view routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("views.login_page"))
        return f(*args, **kwargs)
    return decorated_function


@views_bp.route("/login")
def login_page():
    """Login page."""
    if session.get("logged_in"):
        return redirect(url_for("views.dashboard_page"))
    return render_template("login.html")


@views_bp.route("/")
@login_required
def dashboard_page():
    """Dashboard page."""
    return render_template("dashboard.html", page_id="dashboard")


@views_bp.route("/tasks")
@login_required
def tasks_page():
    """Tasks page."""
    return render_template("tasks.html", page_id="tasks")


@views_bp.route("/notes")
@login_required
def notes_page():
    """Notes page."""
    return render_template("notes.html", page_id="notes")


@views_bp.route("/news")
@login_required
def news_page():
    """News page."""
    return render_template("news.html", page_id="news")


@views_bp.route("/quotes")
@login_required
def quotes_page():
    """Quotes page."""
    return render_template("quotes.html", page_id="quotes")


@views_bp.route("/health")
@login_required
def health_page():
    """Health page."""
    return render_template("health.html", page_id="health")