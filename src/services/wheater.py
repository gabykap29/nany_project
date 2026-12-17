import time

import requests

from core.config import WEATHER_API_KEY, WEATHER_CITY
from schemas.wheater import WeatherInfo


class WeatherService:
    BASE_URL = "https://api.weatherapi.com/v1/current.json"

    def __init__(
        self,
        api_key: str | None = None,
        default_city: str = WEATHER_CITY,
        ttl_seconds: int = 600,
    ) -> None:
        self.api_key = (WEATHER_API_KEY if api_key is None else api_key).strip()
        self.default_city = default_city
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, tuple[float, WeatherInfo]] = {}

    def get_cached(self, city: str | None = None) -> WeatherInfo | None:
        target = (city or self.default_city).strip()
        cached = self._cache.get(target.lower())
        if cached is None:
            return None
        ts, info = cached
        if time.monotonic() - ts <= self.ttl_seconds:
            return info
        return None

    def get_current_weather(
        self,
        city: str | None = None,
        timeout: float = 4.0,
    ) -> WeatherInfo | None:
        """Obtiene el clima actual desde WeatherAPI (con caché en memoria y tolerancia a fallos)."""
        target = (city or self.default_city).strip()
        fresh = self.get_cached(target)
        if fresh is not None:
            return fresh

        if not self.api_key:
            return None

        stale = self._cache.get(target.lower())
        try:
            response = requests.get(
                self.BASE_URL,
                params={"key": self.api_key, "q": target, "lang": "es"},
                timeout=timeout,
            )
            response.raise_for_status()
            payload = response.json()
            info = WeatherInfo.from_api(payload)
            self._cache[target.lower()] = (time.monotonic(), info)
            return info
        except (requests.RequestException, ValueError, KeyError, TypeError):
            return stale[1] if stale is not None else None
