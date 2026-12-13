"""Analytics and dashboard endpoints."""

from __future__ import annotations

from tests.conftest import requires_data

pytestmark = requires_data


def test_dashboard_overview(client, admin_headers):
    body = client.get("/api/v1/dashboard/overview", headers=admin_headers).json()
    assert body["totals"]["enrollments"] == 32593
    assert body["totals"]["unique_students"] == 28785
    assert body["totals"]["modules"] == 7
    assert 0.25 < body["historical_withdrawal_rate"] < 0.35
    assert sum(body["risk_distribution"].values()) == 32593
    assert body["by_presentation"]


def test_academic_performance_analytics(client, admin_headers):
    body = client.get("/api/v1/analytics/academic-performance", headers=admin_headers).json()
    assert body["by_module"]
    assert body["by_course"]
    assert 0 <= body["mean_score"] <= 100
    assert body["score_distribution"]


def test_engagement_analytics(client, admin_headers):
    body = client.get("/api/v1/analytics/engagement", headers=admin_headers).json()
    assert body["by_historical_outcome"]
    assert body["average_clicks_60d"] > 0
    assert body["average_active_days_60d"] > 0


def test_dropout_analytics(client, admin_headers):
    body = client.get("/api/v1/analytics/dropout-risk", headers=admin_headers).json()
    band = body["risk_band_validation"]
    assert band["high_risk_withdrawn_rate"] > band["low_risk_withdrawn_rate"]
    assert len(body["early_engagement_deciles"]) == 10
