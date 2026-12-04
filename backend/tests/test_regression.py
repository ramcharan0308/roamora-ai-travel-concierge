from pathlib import Path
from fastapi.testclient import TestClient

from backend.schemas import Itinerary, TravelCandidate, TripRequest, WeatherData
from backend.server import app, mcp


def test_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "healthy"}


def test_fastmcp_server_identity():
    assert mcp.name == "Roamora"


def test_frontend_ts_contract_fields_present():
    ts_path = Path("frontend/types/roamora.ts")
    if not ts_path.exists():
        # Inside Docker container (/app/backend), frontend is not mounted
        return
    ts_text = ts_path.read_text(encoding="utf-8")
    for model in (TripRequest, TravelCandidate, Itinerary, WeatherData):
        for field_name in model.model_fields.keys():
            assert field_name in ts_text, f"Field '{field_name}' from {model.__name__} missing in roamora.ts"
