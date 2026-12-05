import asyncio
from datetime import date
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from backend.schemas.memory import WeatherCurrent, WeatherDailyDay, WeatherData

OPEN_METEO_FORECAST_HORIZON_DAYS = 3
WEATHER_CACHE_TTL_SECONDS = int(os.getenv("WEATHER_CACHE_TTL_SECONDS", "1800"))
WEATHER_COOLDOWN_SECONDS = int(os.getenv("WEATHER_COOLDOWN_SECONDS", "60"))

_WEATHER_CACHE: Dict[Tuple[float, float], Tuple[float, Dict[str, Any]]] = {}
_INFLIGHT_WEATHER: Dict[Tuple[float, float], asyncio.Task[Optional[Dict[str, Any]]]] = {}
_RATE_LIMIT_COOLDOWN_UNTIL: float = 0.0


def clear_weather_cache() -> None:
    """Clear in-memory Open-Meteo cache and cooldown (for deterministic testing)."""
    global _RATE_LIMIT_COOLDOWN_UNTIL
    _WEATHER_CACHE.clear()
    _INFLIGHT_WEATHER.clear()
    _RATE_LIMIT_COOLDOWN_UNTIL = 0.0


def normalize_weather(
    raw: Optional[Dict[str, Any]],
    *,
    start_date: Optional[date] = None,
    reference_today: Optional[date] = None,
) -> WeatherData:
    """Normalize Open-Meteo API payloads into the WeatherData contract without fabricating data."""
    if not raw or raw.get("error"):
        err = raw.get("error") if isinstance(raw, dict) else "Weather data unavailable"
        return WeatherData(
            available=False,
            data_status="unavailable",
            within_forecast_horizon=False,
            advisory_note="Live weather forecast unavailable; itinerary generated without live weather data.",
            error=str(err),
        )

    is_cached = bool(raw.get("_cached"))
    today = reference_today or date.today()
    within_horizon = True
    advisory_note: Optional[str] = (
        "Showing recently cached weather conditions." if is_cached else None
    )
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

    available = current_obj is not None or len(daily_list) > 0
    data_status = ("cached" if is_cached else "live") if available else "unavailable"
    return WeatherData(
        available=available,
        data_status=data_status,
        latitude=raw.get("latitude"),
        longitude=raw.get("longitude"),
        timezone=raw.get("timezone"),
        current=current_obj,
        daily=daily_list,
        forecast_horizon_days=OPEN_METEO_FORECAST_HORIZON_DAYS,
        within_forecast_horizon=within_horizon,
        advisory_note=advisory_note,
    )


def _parse_retry_after(header_val: Optional[str]) -> Optional[float]:
    if not header_val:
        return None
    try:
        return max(0.0, float(header_val.strip()))
    except ValueError:
        return None


async def _fetch_open_meteo(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    global _RATE_LIMIT_COOLDOWN_UNTIL
    now = time.monotonic()
    if now < _RATE_LIMIT_COOLDOWN_UNTIL:
        return {"error": "Open-Meteo rate-limit cooldown active (HTTP 429)."}

    base_url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": OPEN_METEO_FORECAST_HORIZON_DAYS,
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=8.0) as client:
        for attempt in range(2):
            try:
                response = await client.get(base_url, params=params)
                if response.status_code == 429:
                    retry_after = _parse_retry_after(response.headers.get("Retry-After"))
                    if attempt == 0 and retry_after is not None and retry_after <= 2.5:
                        await asyncio.sleep(retry_after)
                        continue
                    cooldown = min(max(retry_after or WEATHER_COOLDOWN_SECONDS, 10.0), 300.0)
                    _RATE_LIMIT_COOLDOWN_UNTIL = time.monotonic() + cooldown
                    return {"error": f"Open-Meteo HTTP 429 Too Many Requests (cooldown {int(cooldown)}s)."}
                response.raise_for_status()
                data = response.json()
                data["_cached"] = False
                data["normalized"] = normalize_weather(data).model_dump()
                return data
            except httpx.TimeoutException:
                if attempt == 0:
                    await asyncio.sleep(0.3)
                    continue
                return {"error": "Open-Meteo request timed out."}
            except Exception as e:
                return {"error": f"Open-Meteo request failed: {type(e).__name__}"}
    return {"error": "Open-Meteo unavailable."}


async def get_weather_forecast(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """Get current weather and 3-day forecast using Open-Meteo with TTL cache and deduplication."""
    key = (round(float(lat), 2), round(float(lon), 2))
    now = time.monotonic()

    cached = _WEATHER_CACHE.get(key)
    if cached is not None:
        expires_at, payload = cached
        if now < expires_at:
            out = dict(payload)
            out["_cached"] = True
            out["normalized"] = normalize_weather(out).model_dump()
            return out

    inflight = _INFLIGHT_WEATHER.get(key)
    if inflight is None:
        inflight = asyncio.create_task(_fetch_open_meteo(lat, lon))
        _INFLIGHT_WEATHER[key] = inflight

    try:
        res = await inflight
    finally:
        if _INFLIGHT_WEATHER.get(key) is inflight:
            _INFLIGHT_WEATHER.pop(key, None)

    if res and not res.get("error"):
        _WEATHER_CACHE[key] = (time.monotonic() + WEATHER_CACHE_TTL_SECONDS, dict(res))
    return res
