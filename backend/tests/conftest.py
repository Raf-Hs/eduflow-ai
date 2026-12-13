"""Shared pytest fixtures.

Environment overrides are applied before the application package is imported
so the test suite runs against an isolated SQLite database.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

TMP_DIR = Path(tempfile.mkdtemp(prefix="eduflow-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'test.db').as_posix()}"
os.environ["RATE_LIMIT_PER_MINUTE"] = "100000"
os.environ["SEED_DEMO_USERS"] = "true"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789"
os.environ.pop("OPENAI_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]


def _data_ready() -> bool:
    from app.services.data_catalog import data_available

    return data_available()


def _model_ready() -> bool:
    from app.core.config import settings

    return (settings.model_dir / "dropout_risk_model.joblib").exists()


requires_data = pytest.mark.skipif(
    not _data_ready(), reason="Gold data not built (run the data pipeline)"
)
requires_model = pytest.mark.skipif(
    not _model_ready(), reason="Model artifact not trained"
)


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_headers(client: TestClient) -> dict[str, str]:
    return _login(client, "admin@eduflow.demo", "Admin123!")


@pytest.fixture(scope="session")
def advisor_headers(client: TestClient) -> dict[str, str]:
    return _login(client, "advisor@eduflow.demo", "Advisor123!")


@pytest.fixture(scope="session")
def analyst_headers(client: TestClient) -> dict[str, str]:
    return _login(client, "analyst@eduflow.demo", "Analyst123!")


@pytest.fixture(scope="session")
def viewer_headers(client: TestClient) -> dict[str, str]:
    return _login(client, "viewer@eduflow.demo", "Viewer123!")


@pytest.fixture()
def db_session():
    from app.core.database import SessionLocal

    with SessionLocal() as session:
        yield session
