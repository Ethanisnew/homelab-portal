"""Shared Gleaner headline fetching, used by the portal and the morning email."""
import re
import time
import feedparser

FEED_URL = "https://jamaica-gleaner.com/feed/news.xml"
CACHE_SECONDS = 600

# Order matters: the first matching category wins.
PATTERNS = {
    "crime": r"\b(?:crime|murder|police|shooting|robbery|court|charged|gun)",
    "finance": r"\b(?:finance|business|economy|bank|tax|dollar|trade|investment)",
    "politics": r"\b(?:politic|minister|parliament|government|opposition|senate|policy)|\bmp\b",
}
PATTERNS = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}
LIMITS = {"crime": 5, "finance": 5, "politics": 5, "general": 3}

_cache = {"at": 0.0, "data": None}


def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def get_headlines():
    """Returns {'crime': [...], 'finance': [...], 'politics': [...], 'general': [...]}.
    Each item is {'title', 'link', 'summary'}. Cached for 10 minutes."""
    if _cache["data"] and time.time() - _cache["at"] < CACHE_SECONDS:
        return _cache["data"]

    grouped = {k: [] for k in LIMITS}
    for entry in feedparser.parse(FEED_URL).entries[:30]:
        title, summary = _clean(entry.get("title")), _clean(entry.get("summary"))
        text = f"{title} {summary}"
        cat = next((k for k, p in PATTERNS.items() if p.search(text)), "general")
        if len(grouped[cat]) < LIMITS[cat]:
            grouped[cat].append({"title": title, "link": entry.get("link", ""), "summary": summary[:200]})

    _cache.update(at=time.time(), data=grouped)
    return grouped
