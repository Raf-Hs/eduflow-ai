"""Health and meta endpoints."""

from __future__ import annotations


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["components"]["database"] == "ok"
    assert body["components"]["database_dialect"] == "sqlite"
    assert "ml_model" in body["components"]


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["docs"] == "/docs"


def test_openapi_schema(client):
    schema = client.get("/openapi.json").json()
    assert schema["info"]["title"] == "EduFlow AI"
    assert "/api/v1/agents/chat" in schema["paths"]


def test_unauthenticated_dashboard_is_rejected(client):
    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
