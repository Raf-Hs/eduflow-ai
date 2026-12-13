"""Report generation, preview and download."""

from __future__ import annotations

from tests.conftest import requires_data

pytestmark = requires_data


def test_generate_csv_report_and_download(client, analyst_headers):
    response = client.post(
        "/api/v1/reports/generate",
        headers=analyst_headers,
        json={"report_type": "institutional", "format": "csv", "title": "Pytest CSV"},
    )
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["format"] == "csv"
    assert report["status"] == "completed"

    preview = client.get(f"/api/v1/reports/{report['id']}/preview", headers=analyst_headers)
    assert preview.status_code == 200
    assert preview.json()["rows"]

    download = client.get(f"/api/v1/reports/{report['id']}/download", headers=analyst_headers)
    assert download.status_code == 200
    assert b"code_module" in download.content


def test_generate_pdf_report(client, analyst_headers):
    response = client.post(
        "/api/v1/reports/generate",
        headers=analyst_headers,
        json={"report_type": "dropout_risk", "format": "pdf"},
    )
    assert response.status_code == 200, response.text
    report = response.json()
    download = client.get(f"/api/v1/reports/{report['id']}/download", headers=analyst_headers)
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")


def test_student_report_requires_valid_student(client, analyst_headers):
    response = client.post(
        "/api/v1/reports/generate",
        headers=analyst_headers,
        json={
            "report_type": "student",
            "format": "csv",
            "parameters": {"student_id": 999999999},
        },
    )
    assert response.status_code == 422


def test_report_not_found(client, analyst_headers):
    assert client.get("/api/v1/reports/nope", headers=analyst_headers).status_code == 404
