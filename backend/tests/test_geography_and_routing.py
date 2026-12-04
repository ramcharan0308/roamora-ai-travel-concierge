from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pytest

from backend.data.kerala_catalog import filter_candidates
from backend.planner.geography import (
    estimate_geographic_route,
    haversine_km,
    nearest_neighbor_order,
)
from backend.schemas import CandidateCategory
from backend.tools.costs import estimate_travel_costs, reset_route_matrix_circuit_breaker


def test_haversine_known_identical_and_invalid():
    assert haversine_km(9.9658, 76.2421, 9.9658, 76.2421) == 0.0
    # Kochi to Munnar straight-line is ~90-100 km
    dist = haversine_km(9.9658, 76.2421, 10.0889, 77.0595)
    assert 85.0 <= dist <= 105.0

    with pytest.raises(ValueError):
        haversine_km(95.0, 76.0, 10.0, 77.0)
    with pytest.raises(ValueError):
        haversine_km(10.0, 190.0, 10.0, 77.0)


def test_estimate_geographic_route_road_factor():
    est = estimate_geographic_route(
        "Kochi", 9.9658, 76.2421, "Munnar", 10.0889, 77.0595, road_factor_override=1.45
    )
    assert est.method == "estimated_geographic"
    assert est.distance_km > 120.0
    assert est.duration_min > 180


def test_nearest_neighbor_ordering_deterministic():
    acts = filter_candidates(destination="Kochi", category=CandidateCategory.ACTIVITY)[:5]
    ordered_1 = nearest_neighbor_order(9.9658, 76.2421, acts)
    ordered_2 = nearest_neighbor_order(9.9658, 76.2421, list(reversed(acts)))
    assert [a.candidate_id for a in ordered_1] == [a.candidate_id for a in ordered_2]


@pytest.mark.asyncio
async def test_route_matrix_403_fallback_and_circuit_breaker(monkeypatch):
    reset_route_matrix_circuit_breaker()
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "dummy-test-key")

    mock_resp = MagicMock()
    mock_resp.status_code = 403
    mock_post = AsyncMock(return_value=mock_resp)

    with patch("httpx.AsyncClient.post", mock_post):
        res1 = await estimate_travel_costs([{"lat": 9.9658, "lon": 76.2421}], [{"lat": 10.0889, "lon": 77.0595}])
        assert res1["fallback_used"] is True
        assert res1["method"] == "estimated_geographic"
        assert mock_post.call_count == 1

        # Second call uses circuit breaker without hitting API again
        res2 = await estimate_travel_costs([{"lat": 9.9658, "lon": 76.2421}], [{"lat": 10.0889, "lon": 77.0595}])
        assert res2["fallback_used"] is True
        assert mock_post.call_count == 1

    reset_route_matrix_circuit_breaker()


@pytest.mark.asyncio
async def test_route_matrix_timeout_fallback(monkeypatch):
    reset_route_matrix_circuit_breaker()
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "dummy-test-key")

    mock_post = AsyncMock(side_effect=httpx.ReadTimeout("timeout"))
    with patch("httpx.AsyncClient.post", mock_post):
        res = await estimate_travel_costs([{"lat": 9.9658, "lon": 76.2421}], [{"lat": 10.0889, "lon": 77.0595}])
        assert res["fallback_used"] is True
        assert res["method"] == "estimated_geographic"
