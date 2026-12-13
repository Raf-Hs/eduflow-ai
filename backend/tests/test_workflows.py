"""End-to-end workflow tests: early warning, human review and idempotency."""

from __future__ import annotations

import uuid

import pytest

from tests.conftest import requires_data, requires_model

pytestmark = [requires_data, requires_model, pytest.mark.integration]


def test_early_warning_creates_case_and_review_resumes_graph(
    client, advisor_headers, admin_headers
):
    key = f"pytest-early-warning-{uuid.uuid4().hex}"
    response = client.post(
        "/api/v1/workflows/early-warning",
        headers=advisor_headers,
        json={"limit": 2, "idempotency_key": key},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "completed"
    assert body["result"]["status"] == "pending_approval"
    assert body["result"]["selection"]["source"] == "ml_highest_risk"
    case = body["case"]
    assert case is not None
    assert case["status"] == "pending_review"
    assert case["communication_draft"]
    assert case["evidence"]["thread_id"]

    replay = client.post(
        "/api/v1/workflows/early-warning",
        headers=advisor_headers,
        json={"limit": 2, "idempotency_key": key},
    )
    assert replay.status_code == 200
    assert replay.json()["idempotent_replay"] is True
    assert replay.json()["case"]["id"] == case["id"]

    review = client.post(
        f"/api/v1/cases/{case['id']}/review",
        headers=advisor_headers,
        json={"decision": "approved", "notes": "Reviewed in pytest"},
    )
    assert review.status_code == 200, review.text
    reviewed = review.json()["case"]
    assert reviewed["status"] == "approved"
    assert reviewed["decision"] == "approved"
    assert reviewed["evidence"]["draft_approved"] is True
    assert reviewed["evidence"]["communication_sent"] is False
    assert review.json()["resume"]["status"] == "completed"

    logs = client.get("/api/v1/audit/logs", headers=admin_headers).json()
    actions = {entry["action"] for entry in logs}
    assert "case.created" in actions
    assert "case.approved" in actions


def test_case_cannot_be_reviewed_twice(client, advisor_headers):
    key = f"pytest-double-review-{uuid.uuid4().hex}"
    body = client.post(
        "/api/v1/workflows/student-support",
        headers=advisor_headers,
        json={"student_id": 11391, "reason": "pytest support", "idempotency_key": key},
    ).json()
    case = body["case"]
    assert case is not None
    first = client.post(
        f"/api/v1/cases/{case['id']}/review",
        headers=advisor_headers,
        json={"decision": "rejected", "notes": "no follow-up"},
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/v1/cases/{case['id']}/review",
        headers=advisor_headers,
        json={"decision": "approved", "notes": "second try"},
    )
    assert second.status_code == 409


def test_performance_analysis_workflow(client, advisor_headers):
    response = client.post(
        "/api/v1/workflows/performance-analysis",
        headers=advisor_headers,
        json={"student_id": 11391, "focus": "assessment trends"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "completed"
    assert body["result"]["final_answer"]
