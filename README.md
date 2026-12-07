# Homelab Portal

A self-hosted dashboard that brings homelab health, personal task tracking, notes, news, weather, and a daily email briefing into one Flask application.

## Project overview

The portal is designed for a small self-hosted environment. It combines host metrics and service checks with a PostgreSQL-backed dashboard, and keeps external integrations configurable through environment variables.

## Features

- **System dashboard:** CPU, memory, and disk usage.
- **Health view:** service availability, storage, network activity, and uptime.
- **Tasks and notes:** create and manage tasks, due dates, and notes.
- **Files:** upload and retrieve files through the authenticated portal.
- **News and quotes:** categorized Jamaica Gleaner headlines and a daily quote.
- **Weather:** current conditions from OpenWeatherMap.
- **Daily briefing:** optional email summary of weather, tasks, and headlines.
- **Authentication:** session-based login backed by password hashes stored in PostgreSQL.

## Architecture and technology

| Area | Implementation |
| --- | --- |
| Web application | Flask routes and JSON API in `app.py` |
| Views | Jinja templates in `templates/` |
| Browser UI | Vanilla JavaScript and CSS in `static/` |
| Persistence | PostgreSQL accessed with `psycopg2` |
| News | RSS parsing and categorization in `gleaner.py` |
| Integrations | OpenWeatherMap and ZenQuotes APIs |
| Email | Standalone briefing generator in `daily_briefing.py` |

The main branch keeps the application deliberately straightforward: the Flask entry point connects the views, API routes, and database operations, while the templates and static assets provide the browser interface.

## Local setup

### Prerequisites

- Python 3.10 or newer
- PostgreSQL
- An OpenWeatherMap API key for weather data

### Install dependencies

From the repository root, create and activate a virtual environment.

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install Flask psutil psycopg2-binary requests python-dotenv feedparser Werkzeug
```

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Flask psutil psycopg2-binary requests python-dotenv feedparser Werkzeug
```

### Configure the environment

Copy `.env.example` to `.env` and replace its placeholder values:

```powershell
Copy-Item .env.example .env
```

On macOS or Linux, use `cp .env.example .env`.

Set a unique `SECRET_KEY`, PostgreSQL connection values, `WEATHER_API_KEY`, and `CITY`. Generate a session key with:

```sh
python -c "import secrets; print(secrets.token_hex(32))"
```

The database must be initialized with the `portal_users`, `todos`, `notes`, and `files` tables expected by the application. The main branch assumes this schema is provisioned separately; it does not include a database bootstrap script. Create a portal user with a Werkzeug password hash before signing in. The optional briefing also needs `BRIEFING_SENDER`, `BRIEFING_APP_PASSWORD`, and `BRIEFING_RECEIVER`.

The one-time account helper in `testing.txt` expects `NEW_USER_USERNAME` and
`NEW_USER_PASSWORD` to be set in `.env`. It deletes any existing account with
that username before inserting the new password hash.

Keep the real `.env` file private. It is ignored by Git; commit only the placeholder template.

### Run the application

```sh
python app.py
```

Open `http://localhost:5000`. The portal stores uploaded files and notes under `uploads/`.

To generate and send the optional daily briefing, configure its email settings and run:

```sh
python daily_briefing.py
```

## Security notes

- Use a unique random `SECRET_KEY` and strong database credentials.
- Keep `.env`, logs, uploaded content, and local database files out of version control.
- Run behind a production WSGI server and a TLS-terminating reverse proxy when deploying beyond a trusted local network.
