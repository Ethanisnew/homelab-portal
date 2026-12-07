"""Weather service for fetching weather data."""
import requests
from dataclasses import dataclass
from typing import Optional

from app.config import config as cfg


@dataclass
class WeatherData:
    """Weather information."""
    city: str
    temp: int
    feels_like: int
    description: str
    humidity: int
    wind_speed: float


class WeatherService:
    """Service for fetching weather data from OpenWeatherMap."""

    def __init__(self, api_key: str = None, city: str = None):
        self.api_key = api_key or cfg["default"].WEATHER_API_KEY
        self.city = city or cfg["default"].CITY
        self.base_url = "https://api.openweathermap.org/data/2.5/weather"
        self.timeout = 8

    def get_weather(self) -> Optional[WeatherData]:
        """Fetch current weather data."""
        if not self.api_key:
            return None

        try:
            response = requests.get(
                self.base_url,
                params={
                    "q": self.city,
                    "appid": self.api_key,
                    "units": "metric",
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()

            if data.get("cod") != 200:
                return None

            return WeatherData(
                city=data["name"],
                temp=round(data["main"]["temp"]),
                feels_like=round(data["main"]["feels_like"]),
                description=data["weather"][0]["description"].title(),
                humidity=data["main"]["humidity"],
                wind_speed=data["wind"]["speed"],
            )
        except (requests.RequestException, KeyError, ValueError):
            return None


# Singleton instance
weather_service = WeatherService()