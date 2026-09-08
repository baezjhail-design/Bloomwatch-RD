"""
Purpose: Smoke test proving the product boots and its health endpoint answers.
         This is the acceptance test for Phase 1.
Inputs:  In-process ASGI requests through FastAPI's TestClient.
Outputs: Pass/fail assertions on GET /api/health.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200():
    response = client.get("/api/health")
    assert response.status_code == 200


def test_health_payload_identifies_the_service():
    body = client.get("/api/health").json()
    # "degraded" is a valid steady state (e.g. Supabase reachable but keyed only
    # with the anon key); the service is still up either way.
    assert body["status"] in ("ok", "degraded")
    assert body["service"] == "bloom-watch-rd"
    assert "demo_mode" in body
    assert body["persistence"]["backend"] in ("supabase", "local")
