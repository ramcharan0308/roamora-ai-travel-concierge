from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from backend.data.kerala_catalog import load_kerala_catalog
from backend.planner.solver import solve_itinerary
from backend.schemas.memory import WeatherData
from backend.schemas.trip import TripRequest, TripVariant
from backend.services.chat_service import create_chat_session, stream_chat_turn
from backend.tools.weather import clear_weather_cache, get_weather_forecast, normalize_weather


@pytest.mark.asyncio
async def test_weather_ttl_cache_and_inflight_deduplication() -> None:
    clear_weather_cache()
    call_count = 0

    class FakeResp:
        status_code = 200
        headers: dict[str, str] = {}

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "latitude": 9.93,
                "longitude": 76.26,
                "timezone": "Asia/Kolkata",
                "current": {"temperature_2m": 29.0, "wind_speed_10m": 10.0, "precipitation": 0.0, "weather_code": 1},
                "daily": {"time": ["2026-12-06"], "temperature_2m_max": [31.0], "temperature_2m_min": [24.0], "precipitation_probability_max": [10]},
            }

    async def fake_get(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        await asyncio.sleep(0.05)
        return FakeResp()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(side_effect=fake_get)

    with patch("backend.tools.weather.httpx.AsyncClient", return_value=mock_client):
        r1, r2, r3 = await asyncio.gather(
            get_weather_forecast(9.931, 76.261),
            get_weather_forecast(9.932, 76.262),
            get_weather_forecast(9.933, 76.263),
        )
        assert call_count == 1
        assert r1 and r1["normalized"]["data_status"] == "live"
        assert r2 and r3

        # Cached hit does not call upstream
        r4 = await get_weather_forecast(9.931, 76.261)
        assert call_count == 1
        assert r4 and r4["normalized"]["data_status"] == "cached"


@pytest.mark.asyncio
async def test_weather_429_respects_retry_after_and_cooldown() -> None:
    clear_weather_cache()
    calls = 0

    class Resp429:
        status_code = 429
        headers = {"Retry-After": "120"}

    async def fake_get(*args, **kwargs):
        nonlocal calls
        calls += 1
        return Resp429()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(side_effect=fake_get)

    with patch("backend.tools.weather.httpx.AsyncClient", return_value=mock_client):
        res1 = await get_weather_forecast(10.08, 77.06)
        assert res1 and "error" in res1
        norm = normalize_weather(res1)
        assert norm.available is False
        assert norm.data_status == "unavailable"

        # Subsequent call during cooldown skips upstream HTTP completely
        res2 = await get_weather_forecast(10.09, 77.07)
        assert calls == 1
        assert res2 and "cooldown" in res2["error"].lower()


def test_itinerary_solves_when_weather_unavailable() -> None:
    req = TripRequest(
        destination="Kerala",
        duration_days=5,
        budget_inr=50000,
        adults=2,
        children=2,
        children_ages=[8, 11],
        departure_city="Kochi",
        budget_scope="destination_only",
    )
    unavailable = WeatherData(available=False, data_status="unavailable", error="HTTP 429")
    itin, fail = solve_itinerary(
        req,
        variant=TripVariant.BALANCED,
        weather_by_dest={"Kochi": unavailable, "Munnar": unavailable, "Alleppey": unavailable},
    )
    assert fail is None
    assert itin is not None
    assert itin.total_estimated_inr <= 50000


def test_four_adult_five_day_kerala_40k_feasible() -> None:
    req = TripRequest(
        destination="Kerala",
        duration_days=5,
        budget_inr=40000,
        adults=4,
        children=0,
        departure_city="Kochi",
        budget_scope="destination_only",
    )
    cands = load_kerala_catalog()
    for v in (TripVariant.BUDGET, TripVariant.BALANCED):
        itin, fail = solve_itinerary(req, variant=v, catalog_override=cands)
        assert fail is None, f"{v.value} failed unexpectedly: {fail}"
        assert itin is not None
        assert itin.within_budget is True
        assert itin.total_estimated_inr <= 40000


def test_genuinely_infeasible_budget_returns_structured_failure() -> None:
    req = TripRequest(
        destination="Kerala",
        duration_days=5,
        budget_inr=12000,
        adults=4,
        children=0,
        departure_city="Kochi",
        budget_scope="destination_only",
    )
    itin, fail = solve_itinerary(req, variant=TripVariant.BALANCED)
    assert itin is None
    assert fail is not None
    assert fail.reason_code == "PROVEN_BUDGET_INFEASIBLE"
    assert any(a.suggested_budget_inr and a.suggested_budget_inr > 12000 for a in fail.alternatives)


@pytest.mark.parametrize(
    "dest,days,adults,budget",
    [
        ("Kochi", 3, 2, 30000),
        ("Munnar", 3, 2, 35000),
        ("Alleppey", 2, 2, 25000),
        ("Kerala", 4, 1, 25000),
    ],
)
def test_multi_destination_and_party_combinations(dest: str, days: int, adults: int, budget: int) -> None:
    req = TripRequest(
        destination=dest,
        duration_days=days,
        budget_inr=budget,
        adults=adults,
        departure_city="Kochi",
        budget_scope="destination_only",
    )
    itin, fail = solve_itinerary(req, variant=TripVariant.BUDGET)
    assert fail is None, f"{dest} {days}d failed: {fail}"
    assert itin is not None
    assert itin.total_estimated_inr <= budget


@pytest.mark.asyncio
async def test_sse_infeasible_turn_emits_error_and_terminal_done(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_url = f"sqlite+aiosqlite:///{(tmp_path / 'sse_infeasible.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("LLM_MODE", "mock")
    monkeypatch.setenv("TRAVEL_DATA_MODE", "fixture")

    import backend.db.session as db_session
    from backend.db.migrate import run_migrations_on_startup

    db_session._engine = None
    db_session._session_factory = None
    run_migrations_on_startup()

    factory = db_session.get_session_factory()
    async with factory() as db:
        sess = await create_chat_session(db, owner_id="owner-infeasible-test", title="Infeasible Test")
        sid = sess.id

    events: list[str] = []
    async for frame in stream_chat_turn(
        session_id=sid,
        owner_id="owner-infeasible-test",
        content="Plan a 5-day trip to Kerala for 4 adults under ₹12,000. Start and finish in Kochi. The budget covers expenses within Kerala.",
        client_request_id="req-infeasible-1",
        llm_mode="mock",
        travel_data_mode="fixture",
    ):
        for line in frame.splitlines():
            if line.startswith("event:"):
                events.append(line.split(":", 1)[1].strip())

    assert "error" in events
    assert "done" in events
    assert events[-1] == "done"
    await db_session.close_db()
