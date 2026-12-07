#!/usr/bin/env python3
"""
Daily Briefing Generator - Creates beautiful, engaging email briefings.
Optimized for readability across email clients with modern design.
"""
import datetime
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

import psycopg2
import requests
from dotenv import load_dotenv

from app.services.news import news_service, NewsData
from app.services.weather import weather_service, WeatherData
from app.models import get_db_connection

load_dotenv()

# Configuration
SENDER_EMAIL = os.environ["BRIEFING_SENDER"]
SENDER_PASSWORD = os.environ["BRIEFING_APP_PASSWORD"]
RECEIVER_EMAIL = os.environ["BRIEFING_RECEIVER"]

DB_CONFIG = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    database=os.environ.get("DB_NAME", "homelab_app"),
    user=os.environ.get("DB_USER", "postgres"),
    password=os.environ["DB_PASS"],
    connect_timeout=5,
)

WEATHER_API_KEY = os.environ["WEATHER_API_KEY"]
CITY = os.environ.get("BRIEFING_CITY", "replace-with-city")

# Jamaica timezone (UTC-5, no DST)
JAMAICA = datetime.timezone(datetime.timedelta(hours=-5))

# Design System Colors
COLORS = {
    "bg": "#0d1a1b",
    "panel": "#13262a",
    "line": "#264348",
    "text": "#e9e4d4",
    "dim": "#8da29d",
    "gold": "#e6b53c",
    "bad": "#ff6b5c",
    "ok": "#62cf84",
    "accent": "#4fc3f7",
}

# Typography
FONTS = {
    "serif": "Georgia, 'Times New Roman', serif",
    "sans": "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif",
    "mono": "ui-monospace, 'SF Mono', Menlo, Consolas, monospace",
}

# News sections with colors
NEWS_SECTIONS = [
    ("crime", "🔴 Crime & Safety", COLORS["bad"]),
    ("finance", "💰 Finance & Business", COLORS["gold"]),
    ("politics", "🏛️ Politics & Government", COLORS["ok"]),
    ("general", "📰 Other Headlines", COLORS["dim"]),
]


def get_weather() -> WeatherData | None:
    """Fetch current weather using the weather service."""
    # Temporarily override the service config
    original_key = weather_service.api_key
    original_city = weather_service.city
    weather_service.api_key = WEATHER_API_KEY
    weather_service.city = CITY
    try:
        return weather_service.get_weather()
    finally:
        weather_service.api_key = original_key
        weather_service.city = original_city


def get_tasks() -> tuple | None:
    """Get tasks from database categorized by due date."""
    try:
        with psycopg2.connect(**DB_CONFIG) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT task, due_date FROM todos WHERE completed = FALSE ORDER BY due_date ASC NULLS LAST, id"
            )
            rows = cur.fetchall()
    except psycopg2.Error as e:
        print(f"Database error: {e}")
        return None

    now = datetime.datetime.now(datetime.timezone.utc)
    overdue, upcoming, undated = [], [], []

    for task, due in rows:
        if due is None:
            undated.append(task)
            continue
        if due.tzinfo is None:
            due = due.replace(tzinfo=datetime.timezone.utc)
        due_jamaica = due.astimezone(JAMAICA)
        if due < now:
            overdue.append((task, due_jamaica))
        else:
            upcoming.append((task, due_jamaica))

    return overdue, upcoming, undated


def get_news() -> NewsData:
    """Get categorized news headlines."""
    return news_service.get_headlines()


# ============================================================
# HTML EMAIL TEMPLATE - Modern, responsive, email-client friendly
# ============================================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="x-apple-disable-message-reformatting">
  <title>Daily Briefing - {date_str}</title>
  <!--[if mso]>
  <noscript>
    <xml>
      <o:OfficeDocumentSettings>
        <o:PixelsPerInch>96</o:PixelsPerInch>
      </o:OfficeDocumentSettings>
    </xml>
  </noscript>
  <![endif]-->
</head>
<body style="margin:0;padding:0;background:{bg};font-family:{sans};" bgcolor="{bg}">
  <!-- Preheader text for email clients -->
  <div style="display:none;max-height:0;overflow:hidden;font-size:1px;line-height:1px;color:{bg};">
    Your daily briefing for {date_str} — Weather, tasks, and Jamaica news.
  </div>

  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{bg};" bgcolor="{bg}">
    <tr>
      <td align="center" style="padding:40px 20px;">
        <!-- Main container -->
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">
          
          <!-- Header -->
          <tr>
            <td style="padding:0 0 32px 0;border-bottom:1px solid {line};">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="padding-left:16px;border-left:4px solid {gold};">
                    <div style="font:600 32px/1.2 {serif};color:{text};margin-bottom:8px;letter-spacing:-0.5px;">
                      Good morning{name_suffix}
                    </div>
                    <div style="font:15px/1.5 {sans};color:{dim};">
                      {date_str}
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Weather Card -->
          <tr>
            <td style="padding:24px 0;">
              {weather_html}
            </td>
          </tr>

          <!-- Tasks Section -->
          <tr>
            <td style="padding:24px 0;">
              {tasks_html}
            </td>
          </tr>

          <!-- News Sections -->
          <tr>
            <td style="padding:24px 0;">
              {news_html}
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding-top:40px;border-top:1px solid {line};">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="font:12px/1.5 {sans};color:{dim};text-align:center;">
                    Sent from the homelab MacBook &bull; {now_iso}
                  </td>
                </tr>
              </table>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


def build_weather_html(weather: WeatherData | None) -> str:
    """Build weather section HTML."""
    if weather:
        return f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;">
          <tr>
            <td style="padding:24px;">
              <div style="display:flex;align-items:baseline;gap:16px;flex-wrap:wrap;">
                <span style="font:600 56px/1 {FONTS['serif']};color:{COLORS['text']};">{weather.temp}°C</span>
                <div>
                  <div style="font:18px/1.3 {FONTS['sans']};color:{COLORS['text']};">{escape(weather.description)}</div>
                  <div style="font:14px/1.5 {FONTS['sans']};color:{COLORS['dim']};margin-top:4px;">
                    Feels like {weather.feels_like}°C &bull; {weather.humidity}% humidity &bull; {weather.wind_speed} m/s wind
                  </div>
                </div>
              </div>
              <div style="font:13px/1.5 {FONTS['sans']};color:{COLORS['dim']};margin-top:16px;padding-top:16px;border-top:1px solid {COLORS['line']};">
                {escape(weather.city)}
              </div>
            </td>
          </tr>
        </table>
        """
    else:
        return f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;">
          <tr>
            <td style="padding:24px;text-align:center;">
              <span style="font:16px/1.5 {FONTS['sans']};color:{COLORS['dim']};">Weather data unavailable at this time</span>
            </td>
          </tr>
        </table>
        """


def format_time(due: datetime.datetime) -> str:
    """Format datetime for display in Jamaica time."""
    return due.strftime("%a %I:%M %p").replace(" 0", " ")


def build_tasks_html(tasks: tuple | None) -> str:
    """Build tasks section HTML."""
    if tasks is None:
        return f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;">
          <tr>
            <td style="padding:24px;">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{COLORS['dim']};text-transform:uppercase;letter-spacing:0.5px;margin-bottom:12px;">Tasks</div>
              <div style="font:15px/1.6 {FONTS['sans']};color:{COLORS['dim']};">Could not connect to the task database.</div>
            </td>
          </tr>
        </table>
        """

    overdue, upcoming, undated = tasks
    sections_html = []

    if overdue:
        items_html = "".join(
            f'<tr><td style="padding:12px 16px;border-bottom:1px solid {COLORS["line"]};">'
            f'<div style="font:15px/1.5 {FONTS["sans"]};color:{COLORS["bad"]};">{escape(t)}</div>'
            f'<div style="font:13px/1.5 {FONTS["sans"]};color:{COLORS["dim"]};margin-top:2px;">Was due {format_time(d)}</div>'
            f'</td></tr>'
            for t, d in overdue
        )
        sections_html.append(f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['bad']};border-radius:12px;margin-bottom:16px;">
          <tr>
            <td style="padding:16px;border-bottom:1px solid {COLORS['bad']};">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{COLORS['bad']};text-transform:uppercase;letter-spacing:0.5px;">⚠ Overdue ({len(overdue)})</div>
            </td>
          </tr>
          {items_html}
        </table>
        """)

    if upcoming:
        items_html = "".join(
            f'<tr><td style="padding:12px 16px;border-bottom:1px solid {COLORS["line"]};">'
            f'<div style="font:15px/1.5 {FONTS["sans"]};color:{COLORS["text"]};">{escape(t)}</div>'
            f'<div style="font:13px/1.5 {FONTS["sans"]};color:{COLORS["dim"]};margin-top:2px;">Due {format_time(d)}</div>'
            f'</td></tr>'
            for t, d in upcoming
        )
        # Remove last border
        items_html = items_html.replace(
            f'border-bottom:1px solid {COLORS["line"]};">',
            '">',
            1
        ) if len(upcoming) == 1 else items_html.rsplit(f'border-bottom:1px solid {COLORS["line"]};">', 1)[0] + '">'
        sections_html.append(f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;margin-bottom:16px;">
          <tr>
            <td style="padding:16px;border-bottom:1px solid {COLORS['line']};">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{COLORS['dim']};text-transform:uppercase;letter-spacing:0.5px;">📋 Upcoming ({len(upcoming)})</div>
            </td>
          </tr>
          {items_html}
        </table>
        """)

    if undated:
        items_html = "".join(
            f'<tr><td style="padding:12px 16px;border-bottom:1px solid {COLORS["line"]};">'
            f'<div style="font:15px/1.5 {FONTS["sans"]};color:{COLORS["text"]};">{escape(t)}</div>'
            f'</td></tr>'
            for t in undated
        )
        sections_html.append(f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;margin-bottom:16px;">
          <tr>
            <td style="padding:16px;border-bottom:1px solid {COLORS['line']};">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{COLORS['dim']};text-transform:uppercase;letter-spacing:0.5px;">📌 No Due Date ({len(undated)})</div>
            </td>
          </tr>
          {items_html}
        </table>
        """)

    if not (overdue or upcoming or undated):
        return f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;">
          <tr>
            <td style="padding:24px;text-align:center;">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{COLORS['dim']};text-transform:uppercase;letter-spacing:0.5px;margin-bottom:8px;">Tasks</div>
              <div style="font:15px/1.6 {FONTS['sans']};color:{COLORS['ok']};">✓ All caught up! Nothing pending.</div>
            </td>
          </tr>
        </table>
        """

    return "\n".join(sections_html)


def build_news_html(news: NewsData) -> str:
    """Build news sections HTML."""
    sections_html = []

    for key, name, color in NEWS_SECTIONS:
        items = getattr(news, key, [])
        if not items:
            continue

        items_html = "".join(
            f'<tr><td style="padding:14px 16px;border-bottom:1px solid {COLORS["line"]};">'
            f'<a href="{escape(a.link)}" style="color:{COLORS["text"]};text-decoration:none;font:15px/1.5 {FONTS["sans"]};display:block;" target="_blank">{escape(a.title)}</a>'
            + (f'<div style="font:13px/1.5 {FONTS["sans"]};color:{COLORS["dim"]};margin-top:4px;">{escape(a.summary)}</div>' if a.summary else '')
            + f'</td></tr>'
            for a in items[:3]
        )
        # Remove last border
        items_html = items_html.rsplit(f'border-bottom:1px solid {COLORS["line"]};">', 1)[0] + '">'

        sections_html.append(f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;margin-bottom:16px;">
          <tr>
            <td style="padding:16px;border-bottom:1px solid {color};">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{color};text-transform:uppercase;letter-spacing:0.5px;">{name}</div>
            </td>
          </tr>
          {items_html}
        </table>
        """)

    if not sections_html:
        return f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{COLORS['panel']};border:1px solid {COLORS['line']};border-radius:12px;">
          <tr>
            <td style="padding:24px;text-align:center;">
              <div style="font:600 14px/1.5 {FONTS['sans']};color:{COLORS['dim']};text-transform:uppercase;letter-spacing:0.5px;margin-bottom:8px;">News</div>
              <div style="font:15px/1.6 {FONTS['sans']};color:{COLORS['dim']};">No headlines available at this time.</div>
            </td>
          </tr>
        </table>
        """

    return "\n".join(sections_html)


def build_html_email(now: datetime.datetime, weather: WeatherData | None, tasks: tuple | None, news: NewsData) -> str:
    """Build complete HTML email."""
    date_str = f"{now.strftime('%A, %B')} {now.day}, {now.year}"
    now_iso = now.isoformat()

    weather_html = build_weather_html(weather)
    tasks_html = build_tasks_html(tasks)
    news_html = build_news_html(news)

    return HTML_TEMPLATE.format(
        bg=COLORS["bg"],
        panel=COLORS["panel"],
        line=COLORS["line"],
        text=COLORS["text"],
        dim=COLORS["dim"],
        gold=COLORS["gold"],
        bad=COLORS["bad"],
        ok=COLORS["ok"],
        accent=COLORS["accent"],
        sans=FONTS["sans"],
        serif=FONTS["serif"],
        mono=FONTS["mono"],
        date_str=date_str,
        now_iso=now_iso,
        name_suffix=", Ethan",
        weather_html=weather_html,
        tasks_html=tasks_html,
        news_html=news_html,
    )


# ============================================================
# PLAIN TEXT EMAIL TEMPLATE
# ============================================================

def build_text_email(now: datetime.datetime, weather: WeatherData | None, tasks: tuple | None, news: NewsData) -> str:
    """Build plain text email version."""
    lines = []
    date_str = f"{now.strftime('%A, %B')} {now.day}, {now.year}"

    lines.append(f"Good morning, Ethan")
    lines.append(date_str)
    lines.append("=" * 50)

    # Weather
    lines.append("\n🌤  WEATHER")
    lines.append("-" * 20)
    if weather:
        lines.append(f"  {weather.temp}°C — {weather.description}")
        lines.append(f"  Feels like {weather.feels_like}°C  |  {weather.humidity}% humidity  |  {weather.wind_speed} m/s wind")
        lines.append(f"  {weather.city}")
    else:
        lines.append("  Weather data unavailable")

    # Tasks
    lines.append("\n📋  TASKS")
    lines.append("-" * 20)
    if tasks is None:
        lines.append("  Could not connect to the task database.")
    else:
        overdue, upcoming, undated = tasks

        if overdue:
            lines.append(f"\n  ⚠ OVERDUE ({len(overdue)})")
            for t, d in overdue:
                lines.append(f"  • {t}")
                lines.append(f"    Was due {format_time(d)}")

        if upcoming:
            lines.append(f"\n  📅 UPCOMING ({len(upcoming)})")
            for t, d in upcoming:
                lines.append(f"  • {t}")
                lines.append(f"    Due {format_time(d)}")

        if undated:
            lines.append(f"\n  📌 NO DUE DATE ({len(undated)})")
            for t in undated:
                lines.append(f"  • {t}")

        if not (overdue or upcoming or undated):
            lines.append("  ✓ All caught up! Nothing pending.")

    # News
    lines.append("\n📰  NEWS")
    lines.append("-" * 20)
    for key, name, _ in NEWS_SECTIONS:
        items = getattr(news, key, [])
        if items:
            lines.append(f"\n  {name.upper()}")
            for a in items[:3]:
                lines.append(f"  • {a.title}")
                if a.summary:
                    lines.append(f"    {a.summary[:100]}...")

    lines.append("\n" + "=" * 50)
    lines.append(f"Sent from the homelab MacBook • {now.isoformat()}")

    return "\n".join(lines)


# ============================================================
# EMAIL SENDING
# ============================================================

def send_email() -> bool:
    """Send the daily briefing email."""
    now = datetime.datetime.now(JAMAICA)
    weather = get_weather()
    tasks = get_tasks()
    news = get_news()

    html_body = build_html_email(now, weather, tasks, news)
    text_body = build_text_email(now, weather, tasks, news)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"☀ Daily Briefing — {now.strftime('%A, %B')} {now.day}"
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL

    # Attach both versions (text first, HTML last for preference)
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        print(f"✓ Email sent successfully at {now.isoformat()}")
        return True
    except (smtplib.SMTPException, OSError) as e:
        print(f"✗ Failed to send email: {e}")
        return False


def preview_email() -> str:
    """Generate email preview for testing (returns HTML)."""
    now = datetime.datetime.now(JAMAICA)
    weather = get_weather()
    tasks = get_tasks()
    news = get_news()
    return build_html_email(now, weather, tasks, news)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        # Generate preview HTML file
        html = preview_email()
        with open("briefing_preview.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("Preview saved to briefing_preview.html")
    else:
        send_email()