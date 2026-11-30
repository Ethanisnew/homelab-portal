import datetime
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

import psycopg2
import requests
from dotenv import load_dotenv

from gleaner import get_headlines

load_dotenv()

SENDER_EMAIL = os.environ["BRIEFING_SENDER"]
SENDER_PASSWORD = os.environ["BRIEFING_APP_PASSWORD"]
RECEIVER_EMAIL = os.environ["BRIEFING_RECEIVER"]
DB = dict(host=os.environ.get("DB_HOST", "localhost"), database=os.environ.get("DB_NAME", "homelab_app"),
          user=os.environ.get("DB_USER", "postgres"), password=os.environ["DB_PASS"], connect_timeout=5)
WEATHER_API_KEY = os.environ["WEATHER_API_KEY"]
CITY = os.environ.get("BRIEFING_CITY", "replace-with-city")

JAMAICA = datetime.timezone(datetime.timedelta(hours=-5))  # no DST
BG, LINE, TEXT, DIM = "#0d1a1b", "#264348", "#e9e4d4", "#8da29d"
GOLD, BAD, OK = "#e6b53c", "#ff6b5c", "#62cf84"
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
NEWS_SECTIONS = [("crime", "Crime", BAD), ("finance", "Finance", GOLD), ("politics", "Politics", OK)]


# ---------- Data ----------
def get_weather():
    try:
        res = requests.get("https://api.openweathermap.org/data/2.5/weather",
                           params={"q": CITY, "appid": WEATHER_API_KEY, "units": "metric"}, timeout=10).json()
        if res.get("cod") == 200:
            return {"temp": round(res["main"]["temp"]), "desc": res["weather"][0]["description"].title(),
                    "humidity": res["main"]["humidity"]}
    except (requests.RequestException, KeyError, ValueError) as e:
        print(f"Weather error: {e}")
    return None


def get_tasks():
    """Returns (overdue, upcoming, undated) or None if the database is unreachable.
    overdue/upcoming are lists of (task, due) with due in Jamaica time."""
    try:
        with psycopg2.connect(**DB) as conn, conn.cursor() as cur:
            cur.execute("SELECT task, due_date FROM todos WHERE completed = FALSE ORDER BY due_date ASC NULLS LAST, id")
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
        (overdue if due < now else upcoming).append((task, due.astimezone(JAMAICA)))
    return overdue, upcoming, undated


def get_news():
    try:
        return get_headlines()
    except Exception as e:
        print(f"News error: {e}")
        return {}


# ---------- HTML ----------
def label(text, color=None):
    dot = f'<span style="color:{color};">&#9679;</span>&nbsp;' if color else ""
    return f'<p style="margin:36px 0 12px;font:600 14px {SANS};color:{DIM};">{dot}{escape(text)}</p>'


def row(inner, color=TEXT):
    return (f'<tr><td style="padding:13px 0;border-bottom:1px solid {LINE};font:16px/1.5 {SANS};'
            f'color:{color};">{inner}</td></tr>')


def section(title, rows, color=None):
    return (f'<tr><td>{label(title, color)}<table role="presentation" width="100%" cellpadding="0" '
            f'cellspacing="0" style="border-top:1px solid {LINE};">{"".join(rows)}</table></td></tr>')


def when(due):
    return f'<span style="font-size:13px;color:{DIM};"> {due.strftime("%a %I:%M %p").replace(" 0", " ")}</span>'


def build_html(now, weather, tasks, news):
    date_str = f"{now.strftime('%A, %B')} {now.day}, {now.year}"
    if weather:
        wx = (f'<span style="font:500 40px {SERIF};color:{TEXT};">{weather["temp"]}°C</span>'
              f'<span style="font:16px {SANS};color:{TEXT};padding-left:14px;">{escape(weather["desc"])}</span>'
              f'<span style="font:14px {SANS};color:{DIM};padding-left:10px;">{weather["humidity"]}% humidity</span>')
    else:
        wx = f'<span style="font:16px {SANS};color:{DIM};">Weather unavailable right now.</span>'

    parts = [f'<tr><td>{label("Weather")}{wx}</td></tr>']
    if tasks is None:
        parts.append(section("Tasks", [row("Could not reach the task database.", DIM)]))
    else:
        overdue, upcoming, undated = tasks
        if overdue:
            parts.append(section("Overdue", [row(escape(t) + when(d), BAD) for t, d in overdue], BAD))
        if upcoming:
            parts.append(section("Upcoming", [row(escape(t) + when(d)) for t, d in upcoming]))
        if undated:
            parts.append(section("No date", [row(escape(t)) for t in undated]))
        if not (overdue or upcoming or undated):
            parts.append(section("Tasks", [row("Nothing pending.", DIM)]))
    for key, name, color in NEWS_SECTIONS:
        items = news.get(key) or []
        if items:
            parts.append(section(name, [row(f'<a href="{escape(a["link"])}" style="color:{TEXT};text-decoration:none;">'
                                            f'{escape(a["title"])}</a>') for a in items[:3]], color))

    return f"""<!DOCTYPE html>
<html lang="en"><body style="margin:0;padding:0;background:{BG};" bgcolor="{BG}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{BG}" style="background:{BG};">
<tr><td align="center" style="padding:40px 20px;">
  <table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%;">
    <tr><td style="border-left:2px solid {GOLD};padding-left:18px;">
      <div style="font:500 36px/1.1 {SERIF};color:{TEXT};">Good morning, Ethan</div>
      <div style="font:16px {SANS};color:{DIM};padding-top:10px;">{date_str}</div>
    </td></tr>
    {"".join(parts)}
    <tr><td style="padding-top:40px;font:12px {SANS};color:{DIM};">Sent from the homelab MacBook.</td></tr>
  </table>
</td></tr></table>
</body></html>"""


def build_text(now, weather, tasks, news):
    out = [f"Good morning, Ethan. {now.strftime('%A, %B')} {now.day}, {now.year}", ""]
    out.append(f"Weather: {weather['temp']}°C, {weather['desc']}, {weather['humidity']}% humidity"
               if weather else "Weather: unavailable")
    if tasks is None:
        out += ["", "Tasks: could not reach the database."]
    else:
        for title, items, fmt in [("Overdue", tasks[0], "{} (was due {})"), ("Upcoming", tasks[1], "{} (due {})")]:
            if items:
                out += ["", f"{title}:"] + ["- " + fmt.format(t, d.strftime("%a %I:%M %p")) for t, d in items]
        if tasks[2]:
            out += ["", "No date:"] + [f"- {t}" for t in tasks[2]]
    for key, name, _ in NEWS_SECTIONS:
        if news.get(key):
            out += ["", f"{name}:"] + [f"- {a['title']}" for a in news[key][:3]]
    return "\n".join(out)


def send_email():
    now = datetime.datetime.now(JAMAICA)
    weather, tasks, news = get_weather(), get_tasks(), get_news()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Daily briefing: {now.strftime('%A, %B')} {now.day}"
    msg["From"], msg["To"] = SENDER_EMAIL, RECEIVER_EMAIL
    msg.attach(MIMEText(build_text(now, weather, tasks, news), "plain"))
    msg.attach(MIMEText(build_html(now, weather, tasks, news), "html"))  # last part wins

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        print("Email sent successfully!")
    except (smtplib.SMTPException, OSError) as e:
        print(f"Failed to send email: {e}")


if __name__ == "__main__":
    send_email()
