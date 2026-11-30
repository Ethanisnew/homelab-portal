import os
import re
import socket
import time
import datetime
from contextlib import contextmanager

import psutil
import psycopg2
import requests
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory, render_template, session, redirect, url_for
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash
from functools import wraps
from gleaner import get_headlines

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "***REMOVED***")
app.config['PERMANENT_SESSION_LIFETIME'] = datetime.timedelta(minutes=30) # Inactivity timeout

DB = dict(host=os.getenv("DB_HOST", "localhost"), database=os.getenv("DB_NAME", "homelab_app"),
          user=os.getenv("DB_USER", "postgres"), password=os.getenv("DB_PASS"))
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
CITY = os.getenv("CITY", "replace-with-city")

BASE = os.getcwd()
UPLOAD_FOLDER = os.path.join(BASE, "uploads")
NOTES_DIR = os.path.join(UPLOAD_FOLDER, "notes")
os.makedirs(NOTES_DIR, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

psutil.cpu_percent(interval=None)  # prime so later calls don't block

@contextmanager
def db():
    """Yields a cursor, commits on success, always closes the connection."""
    conn = psycopg2.connect(**DB)
    try:
        with conn, conn.cursor() as cur:
            yield cur
    finally:
        conn.close()

def body():
    return request.get_json(silent=True) or {}

# ==========================================
# 🔐 AUTHENTICATION API
# ==========================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            if request.path.startswith('/api/'):
                return jsonify({"error": "Unauthorized"}), 401
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    with db() as cur:
        cur.execute('SELECT password_hash FROM portal_users WHERE username = %s;', (username,))
        user = cur.fetchone()
    
    if user and check_password_hash(user[0], password):
        session.permanent = True
        session['logged_in'] = True
        session['username'] = username
        return jsonify({"message": "Login successful"}), 200
    
    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/api/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"}), 200

# ==========================================
# 🖥️ PAGE ROUTES (HTML Templates)
# ==========================================
@app.route("/")
@login_required
def dashboard_page():
    return render_template("dashboard.html")

@app.route("/tasks")
@login_required
def tasks_page():
    return render_template("tasks.html")

@app.route("/notes")
@login_required
def notes_page():
    return render_template("notes.html")

@app.route("/news")
@login_required
def news_page():
    return render_template("news.html")

@app.route("/quotes")
@login_required
def quotes_page():
    return render_template("quotes.html")

@app.route("/health")
@login_required
def health_page():
    return render_template("health.html")

# ==========================================
# ⚙️ API ROUTES
# ==========================================
@app.route("/api/stats")
@login_required
def stats():
    return jsonify(cpu_percent=psutil.cpu_percent(interval=None),
                   ram_percent=psutil.virtual_memory().percent,
                   disk_percent=psutil.disk_usage("/").percent)

def port_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0

@app.route("/api/security")
@login_required
def security():
    services = {name: {"port": port, "status": port_open(port)} for name, port in
                [("SSH Server", 22), ("PostgreSQL DB", 5432), ("Pi-hole DNS", 53),
                 ("Pi-hole Web", 80), ("Filebrowser", 8081)]}
    services["Homelab Portal"] = {"port": 5000, "status": True}

    bat = psutil.sensors_battery()
    disk, net = psutil.disk_usage("/"), psutil.net_io_counters()
    load = os.getloadavg()
    gb, mb = 1024 ** 3, 1024 ** 2
    return jsonify(
        services=services,
        power={"percent": round(bat.percent) if bat else None,
               "plugged_in": bat.power_plugged if bat else None,
               "time_left": round(bat.secsleft / 60) if bat and bat.secsleft > 0 else None},
        disk={"total_gb": round(disk.total / gb, 1), "used_gb": round(disk.used / gb, 1),
              "free_gb": round(disk.free / gb, 1), "percent_used": disk.percent},
        network={"sent_mb": round(net.bytes_sent / mb, 1), "recv_mb": round(net.bytes_recv / mb, 1)},
        uptime_hours=round((time.time() - psutil.boot_time()) / 3600, 1),
        load={"1min": round(load[0], 2), "5min": round(load[1], 2), "15min": round(load[2], 2)})

@app.route("/api/weather")
@login_required
def weather():
    try:
        data = requests.get("https://api.openweathermap.org/data/2.5/weather",
                            params={"q": CITY, "appid": WEATHER_API_KEY, "units": "metric"}, timeout=8).json()
        if data.get("cod") != 200:
            return jsonify(error="Weather provider rejected the request"), 502
        return jsonify(city=data["name"], temp=round(data["main"]["temp"]),
                       feels_like=round(data["main"]["feels_like"]),
                       description=data["weather"][0]["description"].title(),
                       humidity=data["main"]["humidity"], wind_speed=data["wind"]["speed"])
    except (requests.RequestException, KeyError, ValueError) as e:
        app.logger.warning("Weather error: %s", e)
        return jsonify(error="Weather unavailable"), 502

@app.route("/api/todos", methods=["GET"])
@login_required
def get_todos():
    with db() as cur:
        cur.execute("SELECT id, task, completed, due_date FROM todos "
                    "ORDER BY completed ASC, due_date ASC NULLS LAST, id DESC")
        rows = cur.fetchall()
    return jsonify([{"id": i, "task": t, "completed": c, "due_date": d.isoformat() if d else None}
                    for i, t, c, d in rows])

@app.route("/api/todos", methods=["POST"])
@login_required
def add_todo():
    data = body()
    task = (data.get("task") or "").strip()
    if not task:
        return jsonify(error="Task is required"), 400
    with db() as cur:
        cur.execute("INSERT INTO todos (task, due_date) VALUES (%s, %s) RETURNING id",
                    (task[:500], data.get("due_date")))
        new_id = cur.fetchone()[0]
    return jsonify(message="Task added", id=new_id), 201

@app.route("/api/todos/<int:todo_id>", methods=["PUT"])
@login_required
def toggle_todo(todo_id):
    with db() as cur:
        cur.execute("UPDATE todos SET completed = NOT completed WHERE id = %s RETURNING completed", (todo_id,))
        row = cur.fetchone()
    if not row:
        return jsonify(error="Not found"), 404
    return jsonify(completed=row[0])

@app.route("/api/quotes")
@login_required
def quote():
    try:
        data = requests.get("https://zenquotes.io/api/random", timeout=5).json()
        if isinstance(data, list) and data:
            return jsonify(quote=data[0].get("q", ""), author=data[0].get("a", "Unknown"))
    except (requests.RequestException, ValueError) as e:
        app.logger.warning("Quote error: %s", e)
    return jsonify(quote="The secret of getting ahead is getting started.", author="Mark Twain")

@app.route("/api/notes", methods=["GET"])
@login_required
def list_notes():
    with db() as cur:
        cur.execute("SELECT id, title, filename, created_at FROM notes ORDER BY created_at DESC")
        rows = cur.fetchall()
    return jsonify([{"id": i, "title": t, "filename": f, "created_at": c.isoformat() if c else None}
                    for i, t, f, c in rows])

@app.route("/api/notes", methods=["POST"])
@login_required
def create_note():
    data = body()
    title, content = (data.get("title") or "").strip()[:120], (data.get("content") or "").strip()
    if not title or not content:
        return jsonify(error="Title and content are required"), 400
    slug = re.sub(r"[^a-zA-Z0-9_\- ]", "", title).strip().replace(" ", "_") or "note"
    filename = f"{slug}_{int(time.time())}.md"
    with open(os.path.join(NOTES_DIR, filename), "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n{content}\n")
    with db() as cur:
        cur.execute("INSERT INTO notes (title, content, filename) VALUES (%s, %s, %s) RETURNING id",
                    (title, content, filename))
        new_id = cur.fetchone()[0]
    return jsonify(message="Note created", id=new_id, filename=filename), 201

@app.route("/api/notes/<int:note_id>", methods=["DELETE"])
@login_required
def delete_note(note_id):
    with db() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s RETURNING filename", (note_id,))
        row = cur.fetchone()
    if row:
        path = os.path.join(NOTES_DIR, os.path.basename(row[0]))
        if os.path.exists(path):
            os.remove(path)
    return jsonify(message="Note deleted")

@app.route("/notes/<path:filename>")
@login_required
def view_note(filename):
    return send_from_directory(NOTES_DIR, filename, mimetype="text/plain")

@app.route("/api/news")
@login_required
def news():
    try:
        return jsonify(get_headlines())
    except Exception as e:
        app.logger.warning("News error: %s", e)
        return jsonify(crime=[], finance=[], politics=[], general=[], error="News unavailable"), 502

@app.route("/api/files")
@login_required
def list_files():
    with db() as cur:
        cur.execute("SELECT id, filename, filesize, uploaded_at FROM files ORDER BY uploaded_at DESC")
        rows = cur.fetchall()
    return jsonify([{"id": i, "filename": f, "filesize": s, "uploaded_at": u.isoformat() if u else None}
                    for i, f, s, u in rows])

@app.route("/api/files/upload", methods=["POST"])
@login_required
def upload_file():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(error="No file selected"), 400
    filename = secure_filename(file.filename)
    if not filename:
        return jsonify(error="Invalid filename"), 400
    path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(path)
    with db() as cur:
        cur.execute("INSERT INTO files (filename, filepath, filesize) VALUES (%s, %s, %s)",
                    (filename, path, os.path.getsize(path)))
    return jsonify(message="File uploaded", filename=filename), 201

@app.route("/api/files/download/<path:filename>")
@login_required
def download_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__ == "__main__":
    app.run(host=os.getenv("PORTAL_HOST", "0.0.0.0"), port=5000)