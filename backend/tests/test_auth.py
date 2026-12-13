"""Authentication behaviour."""

from __future__ import annotations


def test_login_success(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@eduflow.demo", "password": "Admin123!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "admin"
    assert body["access_token"]


def test_login_wrong_password(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@eduflow.demo", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_login_unknown_user(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@eduflow.demo", "password": "Whatever123!"},
    )
    assert response.status_code == 401


def test_me_requires_valid_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"}
        ).status_code
        == 401
    )


def test_me_returns_identity(client, advisor_headers):
    response = client.get("/api/v1/auth/me", headers=advisor_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "advisor@eduflow.demo"
    assert response.json()["role"] == "advisor"


def test_login_validation(client):
    response = client.post("/api/v1/auth/login", json={"email": "not-an-email"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
