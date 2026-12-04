from datetime import date
from typing import Any, Dict, List, Optional

import httpx

from backend.schemas.memory import WeatherCurrent, WeatherDailyDay, WeatherData

OPEN_METEO_FORECAST_HORIZON_DAYS = 3


def normalize_weather(
    raw: Optional[Dict[str, Any]],
    *,
    start_date: Optional[date] = None,
    reference_today: Optional[date] = None,
) -> WeatherData:
    """Normalize Open-Meteo API payloads into the WeatherData contract."""
    if not raw or raw.get("error"):
        err = raw.get("error") if isinstance(raw, dict) else "Weather data unavailable"
        return WeatherData(
            available=False,
            within_forecast_horizon=False,
            advisory_note="Live weather forecast unavailable.",
            error=str(err),
        )

    today = reference_today or date.today()
    within_horizon = True
    advisory_note: Optional[str] = None
    if start_date is not None:
        days_ahead = (start_date - today).days
        if days_ahead < 0 or days_ahead >= OPEN_METEO_FORECAST_HORIZON_DAYS:
            within_horizon = False
            advisory_note = (
                f"Requested date ({start_date.isoformat()}) is outside the {OPEN_METEO_FORECAST_HORIZON_DAYS}-day "
                "live forecast horizon; showing current conditions as general reference only."
            )

    current_raw = raw.get("current") or {}
    legacy_raw = raw.get("current_weather") or {}
    current_units = raw.get("current_units") or {}

    temp = current_raw.get("temperature_2m", legacy_raw.get("temperature"))
    wind = current_raw.get("wind_speed_10m", legacy_raw.get("windspeed"))
    precip = current_raw.get("precipitation")
    wcode = current_raw.get("weather_code", legacy_raw.get("weathercode"))

    current_obj: Optional[WeatherCurrent] = None
    if temp is not None or wind is not None or wcode is not None:
        current_obj = WeatherCurrent(
            temperature_2m=temp,
            wind_speed_10m=wind,
            precipitation=precip,
            weather_code=wcode,
            temperature_unit=current_units.get("temperature_2m", "°C"),
            wind_speed_unit=current_units.get("wind_speed_10m", "km/h"),
        )

    daily_raw = raw.get("daily") or {}
    dates = daily_raw.get("time") or []
    t_max = daily_raw.get("temperature_2m_max") or []
    t_min = daily_raw.get("temperature_2m_min") or []
    rain_prob = daily_raw.get("precipitation_probability_max") or []

    daily_list: List[WeatherDailyDay] = []
    for idx, d in enumerate(dates):
        daily_list.append(
            WeatherDailyDay(
                date=str(d),
                temperature_2m_max=t_max[idx] if idx < len(t_max) else None,
                temperature_2m_min=t_min[idx] if idx < len(t_min) else None,
                precipitation_probability_max=rain_prob[idx] if idx < len(rain_prob) else None,
            )
        )

    return WeatherData(
        available=current_obj is not None or len(daily_list) > 0,
        latitude=raw.get("latitude"),
        longitude=raw.get("longitude"),
        timezone=raw.get("timezone"),
        current=current_obj,
        daily=daily_list,
        forecast_horizon_days=OPEN_METEO_FORECAST_HORIZON_DAYS,
        within_forecast_horizon=within_horizon,
        advisory_note=advisory_note,
    )


async def get_weather_forecast(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """Get current weather and 3-day forecast using Open-Meteo."""
    base_url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": OPEN_METEO_FORECAST_HORIZON_DAYS,
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            response = await client.get(base_url, params=params)
            response.raise_for_status()
            data = response.json()
            data["normalized"] = normalize_weather(data).model_dump()
            return data
        except Exception as e:
            print(f"Weather API error: {e}")
            return None
