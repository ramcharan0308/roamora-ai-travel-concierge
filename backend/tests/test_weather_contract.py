from datetime import date

from backend.tools.weather import normalize_weather


def test_normalize_weather_current_schema():
    raw = {
        "latitude": 48.85,
        "longitude": 2.35,
        "timezone": "Europe/Paris",
        "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
        "current": {
            "temperature_2m": 12.5,
            "wind_speed_10m": 9.4,
            "precipitation": 0.0,
            "weather_code": 2,
        },
        "daily": {
            "time": ["2026-12-04", "2026-12-05"],
            "temperature_2m_max": [14.0, 13.0],
            "temperature_2m_min": [6.0, 5.0],
            "precipitation_probability_max": [20, 40],
        },
    }
    w = normalize_weather(raw, start_date=date(2026, 12, 4), reference_today=date(2026, 12, 4))
    assert w.available is True
    assert w.within_forecast_horizon is True
    assert w.current is not None
    assert w.current.temperature_2m == 12.5
    assert w.current.wind_speed_10m == 9.4
    assert len(w.daily) == 2
    assert w.daily[0].precipitation_probability_max == 20


def test_normalize_weather_legacy_and_unavailable():
    legacy = {
        "current_weather": {"temperature": 28.0, "windspeed": 11.2, "weathercode": 0},
        "daily": {"time": ["2026-12-04"], "temperature_2m_max": [31.0], "temperature_2m_min": [23.0]},
    }
    w_leg = normalize_weather(legacy)
    assert w_leg.available is True
    assert w_leg.current is not None
    assert w_leg.current.temperature_2m == 28.0

    w_none = normalize_weather(None)
    assert w_none.available is False
    assert w_none.within_forecast_horizon is False

    w_future = normalize_weather(legacy, start_date=date(2027, 2, 1), reference_today=date(2026, 12, 4))
    assert w_future.within_forecast_horizon is False
    assert w_future.advisory_note is not None
