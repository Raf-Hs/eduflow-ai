"""Health and readiness endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.services.data_catalog import data_available
from app.services.prediction import PredictionService

router = APIRouter(tags=["health"])

VERSION = "1.0.0"


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "unavailable"

    try:
        model = PredictionService().available
    except Exception:
        model = False

    return {
        "status": "ok" if database == "ok" else "degraded",
        "service": settings.app_name,
        "version": VERSION,
        "environment": settings.environment,
        "components": {
            "database": database,
            "database_dialect": "postgresql" if settings.is_postgres else "sqlite",
            "gold_data": "ok" if data_available() else "missing",
            "ml_model": "ok" if model else "missing",
            "llm": "openai" if settings.llm_enabled else "local-deterministic-fallback",
        },
        "note": "Run the data pipeline and training to populate data/model components.",
    }
