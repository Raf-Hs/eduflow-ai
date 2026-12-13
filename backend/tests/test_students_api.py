"""Student endpoints against the real Gold data."""

from __future__ import annotations

from tests.conftest import requires_data, requires_model

pytestmark = requires_data


def test_list_students(client, admin_headers):
    response = client.get("/api/v1/students?page=1&page_size=5", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 32593
    assert len(body["items"]) == 5
    assert body["pages"] > 1
    assert "AAA" in body["filters"]["modules"]


def test_list_students_risk_filter(client, admin_headers):
    response = client.get("/api/v1/students?risk_band=high&page_size=10", headers=admin_headers)
    assert response.status_code == 200
    assert all(item["rule_risk_band"] == "high" for item in response.json()["items"])


def test_student_detail(client, admin_headers):
    response = client.get("/api/v1/students/11391", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["student_id"] == 11391
    assert body["enrollments"]
    assert body["dropout_indicators"]


def test_student_not_found(client, admin_headers):
    response = client.get("/api/v1/students/999999999", headers=admin_headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_student_performance(client, admin_headers):
    response = client.get("/api/v1/students/11391/performance", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["performance"]


@requires_model
def test_student_risk(client, admin_headers):
    response = client.get("/api/v1/students/11391/risk", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert "historical_note" in body
    assert body["ml_available"] is True
    for prediction in body["ml_predictions"]:
        assert 0.0 <= prediction["probability_withdrawn"] <= 1.0
        assert prediction["source"] == "trained_ml_model"


def test_at_risk_endpoint(client, admin_headers):
    response = client.get("/api/v1/students/at-risk?limit=5", headers=admin_headers)
    assert response.status_code == 200
    assert len(response.json()["rule_based"]) <= 5
