# Homelab Portal

A modern, self-hosted personal dashboard for monitoring your homelab infrastructure, managing tasks, taking notes, and staying informed with news and weather.

## Features

- **Dashboard** - Real-time system metrics (CPU, RAM, Disk, Network), weather, and quick task overview
- **Tasks** - Full CRUD task management with due dates, overdue tracking, and completion status
- **Notes** - Rich text notes saved as plain text (.txt) files on the server
- **News** - Categorized headlines from Jamaica Gleaner (Crime, Finance, Politics, General)
- **Quotes** - Daily inspirational quotes from ZenQuotes API
- **Health** - Comprehensive system monitoring (services, power, storage, network, uptime)
- **Daily Briefing** - Beautiful HTML email with weather, tasks, and news

## Tech Stack

- **Backend**: Flask 3.x with modular blueprint architecture
- **Database**: PostgreSQL with psycopg2
- **Frontend**: Vanilla ES6+ JavaScript modules, modern CSS with design system
- **Containerization**: Docker & Docker Compose
- **Production**: Gunicorn with systemd support

## Project Structure

```
homelab-portal/
├── app/                    # Main application package
│   ├── __init__.py         # Flask app factory
│   ├── config.py           # Configuration management
│   ├── models/             # Database models & repositories
│   ├── services/           # Business logic services
│   ├── api/                # API blueprints
│   ├── views/              # Page view blueprints
│   ├── templates/          # Jinja2 templates
│   └── static/             # Static assets
│       ├── css/style.css   # Design system & styles
│       └── js/             # ES6+ modules
├── daily_briefing.py       # Email briefing generator
├── run.py                  # Application entry point
├── requirements.txt        # Python dependencies
├── Dockerfile              # Multi-stage Docker build
├── docker-compose.yml      # Full stack deployment
├── init-db.sql             # Database initialization
├── homelab-portal.service  # Systemd service file
└── .env.example            # Environment template
```

## Quick Start

### Using Docker Compose (Recommended)

1. Clone the repository
2. Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   # Edit .env with your values
   ```
3. Start the stack:
   ```bash
   docker-compose up -d
   ```
4. Access at `http://localhost:5000`

### Manual Installation

1. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env
   ```

4. Initialize database:
   ```bash
   psql -h localhost -U postgres -d homelab_app -f init-db.sql
   ```

5. Run development server:
   ```bash
   python run.py
   ```

## Configuration

All configuration is done via environment variables (see `.env.example`):

| Variable | Description | Required |
|----------|-------------|----------|
| `SECRET_KEY` | Random Flask session signing key | Yes |
| `DB_HOST` | PostgreSQL host | Yes |
| `DB_NAME` | Database name | Yes |
| `DB_USER` | Database user | Yes |
| `DB_PASS` | Database password | Yes |
| `WEATHER_API_KEY` | OpenWeatherMap API key | Yes |
| `CITY` | Location used for weather | Yes |
| `BRIEFING_CITY` | Location used in the email briefing | Optional; defaults to `CITY` |
| `BRIEFING_SENDER` | Gmail address for emails | For briefing |
| `BRIEFING_APP_PASSWORD` | Gmail app password | For briefing |
| `BRIEFING_RECEIVER` | Recipient email | For briefing |
| `NEW_USER_USERNAME` | Account name used by the one-time helper in `testing.txt` | For helper |
| `NEW_USER_PASSWORD` | Password used by the one-time helper in `testing.txt` | For helper |

Generate a random `SECRET_KEY` for each deployment. Do not use the example
values as production credentials.

## Daily Briefing

The daily briefing sends a beautiful HTML email with:
- Current weather with temperature, conditions, humidity, wind
- Tasks organized by Overdue, Upcoming, and No Due Date
- Categorized news headlines (Crime, Finance, Politics, General)

### Running the Briefing

**As a cron job:**
```bash
# Add to crontab (runs daily at 6:00 AM Jamaica time / 11:00 UTC)
0 11 * * * /path/to/venv/bin/python /path/to/daily_briefing.py
```

**With Docker Compose:**
The `briefing` service runs automatically on schedule.

**Manual test:**
```bash
python daily_briefing.py preview  # Generates briefing_preview.html
```

## Deployment

### Production with Docker

```bash
docker-compose -f docker-compose.yml up -d --build
```

### Production with systemd

1. Copy files to `/opt/homelab-portal`
2. Create user: `sudo useradd -r -s /bin/false homelab`
3. Set up virtual environment and install dependencies
4. Copy `homelab-portal.service` to `/etc/systemd/system/`
5. Enable and start:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable homelab-portal
   sudo systemctl start homelab-portal
   ```

### Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name homelab.yourdomain.com;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## API Endpoints

### Authentication
- `POST /api/login` - User login
- `POST /api/logout` - User logout
- `GET /api/check` - Check auth status

### System
- `GET /api/stats` - CPU, RAM, Disk usage
- `GET /api/security` - Full health check
- `GET /api/weather` - Current weather

### Tasks
- `GET /api/todos` - List all tasks
- `POST /api/todos` - Create task
- `PUT /api/todos/<id>` - Toggle completion
- `DELETE /api/todos/<id>` - Delete task

### Notes
- `GET /api/notes` - List all notes
- `POST /api/notes` - Create note
- `GET /api/notes/<id>` - Get note with content
- `DELETE /api/notes/<id>` - Delete note
- `GET /notes/file/<filename>` - View note file

### News & Quotes
- `GET /api/news` - Categorized headlines
- `GET /api/quotes` - Random quote

### Files
- `GET /api/files` - List uploaded files
- `POST /api/files/upload` - Upload file
- `GET /api/files/download/<filename>` - Download file

## Development

### Code Style
- Python: Black, Ruff (linting)
- JavaScript: ES6+ modules, no build step required
- CSS: Custom properties, BEM-like naming

### Running Tests
```bash
pytest tests/ -v
```

## Security Considerations

- All routes require authentication (except login)
- Passwords hashed with bcrypt
- Session cookies are HttpOnly, Secure (in production), SameSite=Lax
- CSRF protection via SameSite cookies
- SQL injection prevented via parameterized queries
- File uploads restricted by type and size
- Rate limiting recommended via reverse proxy

## License

MIT License - Feel free to use and modify for your homelab!

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

Built with ❤️ for the homelab community