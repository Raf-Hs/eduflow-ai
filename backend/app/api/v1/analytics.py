"""Analytics endpoints backed by the Gold layer."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import require_permission
from app.models import User
from app.services.data_catalog import DataCatalog

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/academic-performance")
def academic_performance(
    _: User = Depends(require_permission("analytics:read")),
) -> dict[str, Any]:
    return DataCatalog().academic_performance()


@router.get("/engagement")
def engagement(
    _: User = Depends(require_permission("analytics:read")),
) -> dict[str, Any]:
    return DataCatalog().engagement()


@router.get("/dropout-risk")
def dropout_risk(
    _: User = Depends(require_permission("analytics:read")),
) -> dict[str, Any]:
    return DataCatalog().dropout_risk()
