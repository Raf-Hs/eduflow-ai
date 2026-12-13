"""Dashboard overview endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import require_permission
from app.models import User
from app.services.data_catalog import DataCatalog

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
def overview(_: User = Depends(require_permission("dashboard:read"))) -> dict[str, Any]:
    return DataCatalog().overview()
