"""Quotes service for fetching inspirational quotes."""
import requests
from dataclasses import dataclass
from typing import Optional

from app.config import config as cfg


@dataclass
class QuoteData:
    """Quote information."""
    quote: str
    author: str


class QuotesService:
    """Service for fetching quotes from ZenQuotes API."""

    def __init__(self, api_url: str = "https://zenquotes.io/api/random", timeout: int = 5):
        self.api_url = api_url
        self.timeout = timeout
        self.fallback_quote = QuoteData(
            quote="The secret of getting ahead is getting started.",
            author="Mark Twain",
        )

    def get_random_quote(self) -> QuoteData:
        """Fetch a random quote."""
        try:
            response = requests.get(self.api_url, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            if isinstance(data, list) and data:
                return QuoteData(
                    quote=data[0].get("q", self.fallback_quote.quote),
                    author=data[0].get("a", self.fallback_quote.author),
                )
        except (requests.RequestException, ValueError, KeyError):
            pass

        return self.fallback_quote


# Singleton instance
quotes_service = QuotesService()