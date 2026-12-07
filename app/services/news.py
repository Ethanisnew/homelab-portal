"""News service for fetching and categorizing news headlines."""
import re
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

import feedparser

from app.config import config as cfg


@dataclass
class NewsArticle:
    """News article data."""
    title: str
    link: str
    summary: str


@dataclass
class NewsData:
    """Categorized news data."""
    crime: List[NewsArticle]
    finance: List[NewsArticle]
    politics: List[NewsArticle]
    general: List[NewsArticle]


class NewsService:
    """Service for fetching and categorizing news from Jamaica Gleaner."""

    # Category patterns - order matters, first match wins
    PATTERNS = {
        "crime": re.compile(r"\b(?:crime|murder|police|shooting|robbery|court|charged|gun)\b", re.I),
        "finance": re.compile(r"\b(?:finance|business|economy|bank|tax|dollar|trade|investment)\b", re.I),
        "politics": re.compile(r"\b(?:politic|minister|parliament|government|opposition|senate|policy)\b|\bmp\b", re.I),
    }

    LIMITS = {"crime": 5, "finance": 5, "politics": 5, "general": 3}

    def __init__(self, feed_url: str = None, cache_seconds: int = None):
        self.feed_url = feed_url or cfg["default"].NEWS_FEED_URL
        self.cache_seconds = cache_seconds or cfg["default"].NEWS_CACHE_SECONDS
        self._cache: Dict = {"at": 0.0, "data": None}

    @staticmethod
    def _clean(text: str) -> str:
        """Clean HTML tags and normalize whitespace."""
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()

    def _categorize(self, title: str, summary: str) -> str:
        """Categorize article based on title and summary."""
        text = f"{title} {summary}"
        for category, pattern in self.PATTERNS.items():
            if pattern.search(text):
                return category
        return "general"

    def get_headlines(self) -> NewsData:
        """Get categorized headlines with caching."""
        # Check cache
        if self._cache["data"] and time.time() - self._cache["at"] < self.cache_seconds:
            return self._cache["data"]

        # Fetch and parse feed
        grouped = {k: [] for k in self.LIMITS}

        try:
            feed = feedparser.parse(self.feed_url)
            for entry in feed.entries[:30]:
                title = self._clean(entry.get("title", ""))
                summary = self._clean(entry.get("summary", ""))
                link = entry.get("link", "")

                if not title:
                    continue

                category = self._categorize(title, summary)

                if len(grouped[category]) < self.LIMITS[category]:
                    grouped[category].append(NewsArticle(
                        title=title,
                        link=link,
                        summary=summary[:200],
                    ))
        except Exception:
            # Return empty data on error
            pass

        result = NewsData(
            crime=grouped["crime"],
            finance=grouped["finance"],
            politics=grouped["politics"],
            general=grouped["general"],
        )

        self._cache.update(at=time.time(), data=result)
        return result


# Singleton instance
news_service = NewsService()