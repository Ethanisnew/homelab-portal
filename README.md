# Homelab Portal

A self-hosted Flask dashboard for keeping track of homelab status and everyday tasks.

## Features

- Dashboard with system statistics and weather
- Task list with due dates and completion tracking
- Notes and file uploads
- Jamaica Gleaner headlines and daily quotes
- Health page for system and service information
- Optional daily email briefing

## Requirements

- Python 3.10 or newer
- PostgreSQL
- An OpenWeatherMap API key for weather data

Install the Python dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install Flask psutil psycopg2-binary requests python-dotenv feedparser Werkzeug
```

## Configuration

Copy `.env.example` to `.env` and set your local values there. The `.env` file is
ignored by Git and must not be committed.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session signing key; set a unique, random value |
| `DB_HOST` | PostgreSQL host (defaults to `localhost`) |
| `DB_NAME` | Database name (defaults to `homelab_app`) |
| `DB_USER` | Database user (defaults to `postgres`) |
| `DB_PASS` | Database password |
| `WEATHER_API_KEY` | OpenWeatherMap API key |
| `CITY` | Location used for weather (defaults to `replace-with-city`) |
| `NEW_USER_PASSWORD` | Password for the one-time user helper in `testing.txt` |

The database must contain `portal_users`, `todos`, `notes`, and `files` tables
with the columns used by the application. Create a user with a Werkzeug password
hash in `portal_users` before logging in.

## Run

Start the web application from the repository root:

```powershell
python app.py
```

Open `http://localhost:5000` in a browser. The portal uses a 30-minute session
timeout. Uploaded files and notes are stored under `uploads/`.

To send the optional daily briefing, also set `BRIEFING_SENDER`,
`BRIEFING_APP_PASSWORD`, and `BRIEFING_RECEIVER`, then run:

```powershell
python daily_briefing.py
```

The briefing also needs the database and weather configuration above.

The helper in `testing.txt` reads `NEW_USER_PASSWORD` from `.env`. Use a new,
rotated password there; do not put credentials directly in the script.

## Security

- Keep `.env` and uploaded user data private.
- Use a unique production `SECRET_KEY` and strong database credentials.
- Do not expose the development Flask server directly to the internet; use a
  production WSGI server and a TLS-terminating reverse proxy for deployment.
