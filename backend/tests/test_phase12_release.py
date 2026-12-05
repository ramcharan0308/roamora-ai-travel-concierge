from __future__ import annotations

from types import SimpleNamespace

from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from backend.db.config import get_database_url, get_sync_database_url
from backend.server import app
from backend.services.rate_limit import get_client_ip
from backend.services.session_ownership import verify_csrf_origin


def test_legacy_endpoints_disabled_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROAMORA_ENV", "production")
    monkeypatch.delenv("ENABLE_LEGACY_ENDPOINTS", raising=False)

    client = TestClient(app)
    r1 = client.post("/api/chat", json={"message": "hi", "context": {}})
    r2 = client.post("/api/plan_trip", json={"destination": "Kerala"})
    assert r1.status_code == 404
    assert r2.status_code == 404


def test_csrf_allows_configured_cors_origin_behind_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://roamora-prod.up.railway.app")

    ok_req = SimpleNamespace(
        method="POST",
        headers={"origin": "https://roamora-prod.up.railway.app", "host": "backend.railway.internal:8000"},
    )
    verify_csrf_origin(ok_req)  # Should not raise

    bad_req = SimpleNamespace(
        method="POST",
        headers={"origin": "https://evil.example.com", "host": "backend.railway.internal:8000"},
    )
    with pytest.raises(HTTPException) as exc:
        verify_csrf_origin(bad_req)
    assert exc.value.status_code == 403


def test_database_url_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@pg.internal:5432/railway")
    assert get_database_url() == "postgresql+asyncpg://user:pass@pg.internal:5432/railway"
    assert get_sync_database_url() == "postgresql+psycopg://user:pass@pg.internal:5432/railway"

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@pg.internal:5432/railway")
    assert get_database_url() == "postgresql+asyncpg://user:pass@pg.internal:5432/railway"
    assert get_sync_database_url() == "postgresql+psycopg://user:pass@pg.internal:5432/railway"


def test_trusted_proxy_ip_handling(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "10.0.0.5")

    untrusted_req = SimpleNamespace(
        client=SimpleNamespace(host="203.0.113.99"),
        headers={"x-forwarded-for": "198.51.100.1"},
    )
    assert get_client_ip(untrusted_req) == "203.0.113.99"

    trusted_req = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.5"),
        headers={"x-forwarded-for": "198.51.100.1, 10.0.0.5"},
    )
    assert get_client_ip(trusted_req) == "198.51.100.1"
