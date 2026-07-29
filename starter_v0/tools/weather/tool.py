from __future__ import annotations

import os
from typing import Any

import requests

from tools._shared import TIMEOUT, err

CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def _current(location: str, key: str) -> dict[str, Any]:
    response = requests.get(
        CURRENT_URL,
        params={"q": location, "appid": key, "units": "metric", "lang": "vi"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    weather = (data.get("weather") or [{}])[0]
    main = data.get("main") or {}
    return {
        "location": data.get("name") or location,
        "temperature_c": main.get("temp"),
        "feels_like_c": main.get("feels_like"),
        "condition": weather.get("description"),
        "humidity_pct": main.get("humidity"),
        "wind_speed_ms": (data.get("wind") or {}).get("speed"),
    }


def _forecast(location: str, key: str, days: int) -> list[dict[str, Any]]:
    response = requests.get(
        FORECAST_URL,
        params={"q": location, "appid": key, "units": "metric", "lang": "vi"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    # API trả bản ghi mỗi 3 giờ; lấy 1 điểm/ngày (giữa trưa) trong `days` ngày tới.
    picks: list[dict[str, Any]] = []
    seen_dates: set[str] = set()
    for entry in data.get("list", []):
        date, _, time_of_day = entry.get("dt_txt", "").partition(" ")
        if not date or date in seen_dates:
            continue
        if time_of_day not in ("12:00:00",):
            continue
        seen_dates.add(date)
        weather = (entry.get("weather") or [{}])[0]
        main = entry.get("main") or {}
        picks.append({
            "date": date,
            "temperature_c": main.get("temp"),
            "condition": weather.get("description"),
            "humidity_pct": main.get("humidity"),
        })
        if len(picks) >= days:
            break
    return picks


def get_weather(location: str = "", timeframe: str = "now") -> dict[str, Any]:
    try:
        if not location:
            raise RuntimeError("Missing required argument: location")
        key = os.getenv("WEATHER_API_KEY")
        if not key:
            raise RuntimeError("Missing WEATHER_API_KEY env var")

        timeframe = (timeframe or "now").strip().lower()
        if timeframe == "now":
            return {
                "tool": "get_weather",
                "location": location,
                "timeframe": timeframe,
                "current": _current(location, key),
                "source": "OpenWeatherMap",
            }

        days = 1 if timeframe == "today" else 5
        return {
            "tool": "get_weather",
            "location": location,
            "timeframe": timeframe,
            "forecast": _forecast(location, key, days),
            "source": "OpenWeatherMap",
        }
    except Exception as exc:
        return err("get_weather", exc)
