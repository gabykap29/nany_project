from typing import Any

from pydantic import BaseModel

_FALLBACK_ES = {
    "Sunny": "Soleado",
    "Clear": "Despejado",
    "Partly cloudy": "Parcialmente nublado",
    "Partly Cloudy": "Parcialmente nublado",
    "Cloudy": "Nublado",
    "Overcast": "Cubierto",
    "Mist": "Neblina",
    "Light rain": "Lluvia ligera",
    "Moderate rain": "Lluvia moderada",
    "Heavy rain": "Lluvia intensa",
    "Patchy rain nearby": "Lluvia aislada cerca",
}


class WeatherInfo(BaseModel):
    city: str
    region: str = ""
    temp_c: float
    feelslike_c: float
    condition_text: str
    condition_code: int = 1000
    icon_url: str = ""
    is_day: bool = True
    humidity: int = 0
    wind_kph: float = 0.0
    uv: float | None = None
    chance_of_rain: int | None = None

    @property
    def weather_kind(self) -> str:
        """Clasifica el clima en 'rain', 'cloudy', 'sunny' o 'clear_night'."""
        code = self.condition_code
        rain_codes = {
            1063, 1087, 1150, 1153, 1168, 1171, 1180, 1183, 1186, 1189,
            1192, 1195, 1198, 1201, 1240, 1243, 1246, 1273, 1276, 1279, 1282,
        }
        cloudy_codes = {1003, 1006, 1009, 1030, 1135, 1147}
        text = self.condition_text.lower()

        if code in rain_codes or any(w in text for w in ("lluvia", "llovizna", "tormenta", "rain", "storm")):
            return "rain"
        if code in cloudy_codes or any(w in text for w in ("nublado", "cubierto", "neblina", "cloud", "overcast", "mist")):
            return "cloudy"
        if code == 1000 or any(w in text for w in ("soleado", "despejado", "sunny", "clear")):
            return "sunny" if self.is_day else "clear_night"
        return "cloudy"

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "WeatherInfo":
        loc = data.get("location") or {}
        cur = data.get("current") or {}
        cond = cur.get("condition") or {}

        raw_icon = str(cond.get("icon") or "")
        if raw_icon.startswith("//"):
            raw_icon = f"https:{raw_icon}"

        raw_text = str(cond.get("text") or "").strip()
        condition_text = _FALLBACK_ES.get(raw_text, raw_text)

        return cls(
            city=str(loc.get("name") or "Formosa"),
            region=str(loc.get("region") or ""),
            temp_c=float(cur.get("temp_c") or 0.0),
            feelslike_c=float(cur.get("feelslike_c") or cur.get("temp_c") or 0.0),
            condition_text=condition_text,
            condition_code=int(cond.get("code") or 1000),
            icon_url=raw_icon,
            is_day=bool(cur.get("is_day", 1)),
            humidity=int(cur.get("humidity") or 0),
            wind_kph=float(cur.get("wind_kph") or 0.0),
            uv=float(cur["uv"]) if cur.get("uv") is not None else None,
            chance_of_rain=(
                int(cur["chance_of_rain"]) if cur.get("chance_of_rain") is not None else None
            ),
        )
