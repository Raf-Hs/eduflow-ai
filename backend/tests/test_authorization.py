"""Role-based access control on real routes."""

from __future__ import annotations

from tests.conftest import requires_data


@requires_data
def test_viewer_can_read_dashboard(client, viewer_headers):
    assert client.get("/api/v1/dashboard/overview", headers=viewer_headers).status_code == 200


def test_viewer_cannot_read_cases(client, viewer_headers):
    response = client.get("/api/v1/cases", headers=viewer_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_viewer_cannot_read_audit_logs(client, viewer_headers):
    assert client.get("/api/v1/audit/logs", headers=viewer_headers).status_code == 403


def test_advisor_can_read_cases_but_not_audit(client, advisor_headers):
    assert client.get("/api/v1/cases", headers=advisor_headers).status_code == 200
    assert client.get("/api/v1/audit/logs", headers=advisor_headers).status_code == 403


def test_analyst_can_generate_reports_but_not_review_cases(client, analyst_headers):
    assert client.get("/api/v1/reports", headers=analyst_headers).status_code == 200
    response = client.post(
        "/api/v1/cases/does-not-exist/review",
        headers=analyst_headers,
        json={"decision": "approved", "notes": "x"},
    )
    assert response.status_code == 403


def test_admin_can_read_audit_logs(client, admin_headers):
    response = client.get("/api/v1/audit/logs", headers=admin_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_viewer_cannot_execute_agents(client, viewer_headers):
    response = client.post(
        "/api/v1/agents/execute",
        headers=viewer_headers,
        json={"agent": "reporting", "request": "summary"},
    )
    assert response.status_code == 403
